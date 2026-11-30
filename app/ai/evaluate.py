"""实验7 评测脚本：同一测试集、同一判定规则，对比基线与原型。

基线 baseline：只有规则检测器（手机号/邮箱/身份证号），没有语义能力。
原型   prototype：规则检测器 + 本地模型语义识别（姓名/地址）。

用法：
    python -m app.ai.evaluate --version baseline
    python -m app.ai.evaluate --version v1
    python -m app.ai.evaluate --version v2
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections import defaultdict

from app.detectors.rule_detector import RuleDetector
from app.ai.semantic_detector import LocalSemanticDetector, load_config
from app.ai.pipeline import run_pipeline

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
ART = os.path.join(ROOT, "artifacts")
os.makedirs(ART, exist_ok=True)

FORMAT_TYPES = ("PHONE", "EMAIL", "ID_CARD")
SEMANTIC_TYPES = ("PERSON", "ADDRESS")
ALL_TYPES = FORMAT_TYPES + SEMANTIC_TYPES


def load_eval() -> list[dict]:
    with open(os.path.join(BASE, "eval", "entities_eval.json"), encoding="utf-8") as f:
        return json.load(f)["samples"]


def gold_spans(sample: dict) -> list[tuple[str, int, int]]:
    spans: list[tuple[str, int, int]] = []
    text = sample["text"]
    for item in sample["gold"]:
        start = 0
        while True:
            pos = text.find(item["text"], start)
            if pos < 0:
                break
            spans.append((item["type"], pos, pos + len(item["text"])))
            start = pos + len(item["text"])
    return spans


def predict_baseline(text: str) -> list[dict]:
    return [{"type": c.type, "start": c.start, "end": c.end, "confidence": c.confidence, "source": "rule"}
            for c in RuleDetector().detect(text)]


def predict_prototype(text: str, detector: LocalSemanticDetector, postprocess: bool = True) -> tuple[list[dict], str, tuple[int, int]]:
    """与 Web 应用使用同一条流水线，保证评测结果与线上行为一致。"""
    res = run_pipeline(text, use_semantic=True, detector=detector, postprocess=postprocess)
    usage = (res.latency_ms.get("prompt_tokens", 0), res.latency_ms.get("completion_tokens", 0))
    return res.entities, res.semantic_status, usage


def score(preds: list[dict], golds: list[tuple[str, int, int]]) -> tuple[dict, list[dict]]:
    matched_gold = set()
    rows = []
    for p in preds:
        hit = None
        for i, (t, s, e) in enumerate(golds):
            if i in matched_gold:
                continue
            if t == p["type"] and s == p["start"] and e == p["end"]:
                hit = i
                matched_gold.add(i)
                break
        rows.append({**p, "ok": hit is not None})
    fp = [r for r in rows if not r["ok"]]
    fn = [g for i, g in enumerate(golds) if i not in matched_gold]
    return {"rows": rows, "fp": fp, "fn": fn}, rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", choices=["baseline", "v1", "v2"], required=True)
    ap.add_argument("--no-postprocess", action="store_true", help="复现初版：关闭程序侧校验")
    args = ap.parse_args()

    cfg = load_config()
    cfg["prompt_version"] = args.version if args.version in ("v1", "v2") else cfg["prompt_version"]
    detector = LocalSemanticDetector(cfg) if args.version in ("v1", "v2") else None

    samples = load_eval()
    per_type = {t: {"tp": 0, "fp": 0, "fn": 0} for t in ALL_TYPES}
    records = []
    total_latency = 0.0
    model_calls = 0
    total_prompt_tokens = 0
    total_completion_tokens = 0

    for s in samples:
        golds = gold_spans(s)
        t0 = time.perf_counter()
        sem_status = "n/a"
        if args.version == "baseline":
            preds = predict_baseline(s["text"])
        else:
            preds, sem_status, usage = predict_prototype(s["text"], detector, postprocess=not args.no_postprocess)
            model_calls += 1
            total_prompt_tokens += usage[0]
            total_completion_tokens += usage[1]
        elapsed = (time.perf_counter() - t0) * 1000
        total_latency += elapsed

        res, _ = score(preds, golds)
        tp_count = sum(1 for r in res["rows"] if r["ok"])
        for t in ALL_TYPES:
            per_type[t]["tp"] += sum(1 for r in res["rows"] if r["ok"] and r["type"] == t)
            per_type[t]["fp"] += sum(1 for r in res["fp"] if r["type"] == t)
            per_type[t]["fn"] += sum(1 for g in res["fn"] if g[0] == t)

        records.append({
            "id": s["id"],
            "category": s["category"],
            "text": s["text"],
            "gold": [{"type": t, "start": a, "end": b, "text": s["text"][a:b]} for t, a, b in golds],
            "predicted": [{**r, "text": s["text"][r["start"]:r["end"]]} for r in res["rows"]],
            "false_positive": [{"type": r["type"], "text": s["text"][r["start"]:r["end"]]} for r in res["fp"]],
            "missed": [{"type": t, "text": s["text"][a:b]} for t, a, b in res["fn"]],
            "latency_ms": round(elapsed, 1),
            "semantic_status": sem_status,
            "tp": tp_count,
        })

    summary = {}
    for t, c in per_type.items():
        p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 0.0
        r = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        summary[t] = {"tp": c["tp"], "fp": c["fp"], "fn": c["fn"],
                      "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}

    fmt = {t: summary[t] for t in FORMAT_TYPES}
    sem_ = {t: summary[t] for t in SEMANTIC_TYPES}

    def micro(group: dict) -> dict:
        tp = sum(v["tp"] for v in group.values())
        fp = sum(v["fp"] for v in group.values())
        fn = sum(v["fn"] for v in group.values())
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3), "tp": tp, "fp": fp, "fn": fn}

    result = {
        "version": args.version,
        "model": cfg["model"] if args.version != "baseline" else "none",
        "prompt_version": detector.prompt_version if detector else "n/a",
        "postprocess": not args.no_postprocess,
        "sample_count": len(samples),
        "model_calls": model_calls,
        "prompt_tokens": total_prompt_tokens,
        "completion_tokens": total_completion_tokens,
        "avg_latency_ms": round(total_latency / len(samples), 1),
        "per_type": summary,
        "format_micro": micro(fmt),
        "semantic_micro": micro(sem_),
        "records": records,
    }

    out = os.path.join(ART, f"eval_{args.version}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"version={args.version} model={result['model']} samples={len(samples)} calls={model_calls}")
    print(f"{'类型':10s} {'TP':>3} {'FP':>3} {'FN':>3} {'P':>6} {'R':>6} {'F1':>6}")
    for t in ALL_TYPES:
        v = summary[t]
        print(f"{t:10s} {v['tp']:3d} {v['fp']:3d} {v['fn']:3d} {v['precision']:6.3f} {v['recall']:6.3f} {v['f1']:6.3f}")
    fm, sm = result["format_micro"], result["semantic_micro"]
    print(f"格式类 micro: P={fm['precision']:.3f} R={fm['recall']:.3f} F1={fm['f1']:.3f}")
    print(f"语义类 micro: P={sm['precision']:.3f} R={sm['recall']:.3f} F1={sm['f1']:.3f}")
    print(f"平均耗时 {result['avg_latency_ms']} ms/样本")
    print("saved", out)


if __name__ == "__main__":
    main()
