"""实验9 评测脚本：同一批用例分别跑基线、第一轮和第二轮。

检测类用例调用与 Web 检测接口相同的 run_pipeline（本地模型 + 规则），
状态、校验和降级类用例通过 FastAPI 接口调用，全程不依赖人工。
用法：
    python -m app.ai.evaluate_exp9 --label baseline
    python -m app.ai.evaluate_exp9 --label r1
    python -m app.ai.evaluate_exp9 --label r2
    python -m app.ai.evaluate_exp9 --mode stability --label baseline --ids E07,E13,E18,E19 --times 3
"""
from __future__ import annotations

import argparse
import json
import os
import time
import uuid
from collections import Counter

from fastapi.testclient import TestClient

import web.app as webapp
from app.ai.pipeline import run_pipeline

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
CASES = os.path.join(BASE, "eval", "exp9_cases.json")
ART = os.path.join(ROOT, "artifacts", "exp9")
os.makedirs(ART, exist_ok=True)


def _text_of(case: dict) -> str:
    if case.get("repeat"):
        return case["text"] * int(case["repeat"])
    return case.get("text", "")


def _normalise_pred(result) -> list[tuple[str, str]]:
    out = []
    for e in result.entities:
        text = ""
        # 调用方会在 run_case 里把原文放进 scope；这里只返回类型便于下方检查
        out.append((e["type"], e["start"], e["end"], e["source"]))
    return out


def _check_detect(result, text: str, case: dict) -> tuple[bool, str]:
    pred = Counter((e["type"], text[e["start"]:e["end"]]) for e in result.entities)
    expected = Counter()
    for item in case.get("expected", []):
        count = int(item.get("count", 1))
        expected[(item["type"], item["text"])] += count

    missing = expected - pred
    extra = pred - expected
    forbidden = [(f["type"], f["text"]) for f in case.get("forbid", []) if (f["type"], f["text"]) in pred]
    reasons = []
    if missing:
        reasons.append("缺少：" + "、".join(f"{t}:{v}×{n}" for (t, v), n in missing.items()))
    if extra:
        reasons.append("多出：" + "、".join(f"{t}:{v}×{n}" for (t, v), n in extra.items()))
    if forbidden:
        reasons.append("命中禁止项：" + "、".join(f"{t}:{v}" for t, v in forbidden))
    if result.semantic_status != "ok":
        reasons.append(f"语义模型状态={result.semantic_status}")
    for e in result.entities:
        if not all(k in e for k in ("type", "start", "end", "confidence", "source")):
            reasons.append("候选字段不完整")
            break
    if result.mode not in ("rules_and_local_llm", "rules_only"):
        reasons.append(f"mode={result.mode}")
    return (not reasons), "；".join(reasons) if reasons else "通过"


def run_case(client: TestClient, case: dict) -> dict:
    started = time.perf_counter()
    case_id = case["id"]
    run_id = f"EV9-{case_id}-{uuid.uuid4().hex[:6]}"
    result = {
        "id": case_id,
        "category": case["category"],
        "type": case.get("type", "detect"),
        "input": _text_of(case)[:200],
        "run_id": run_id,
        "task_id": "",
        "passed": False,
        "reason": "",
        "error": "",
        "latency_ms": 0.0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "trace": [],
        "manual_judgement": "",
    }
    try:
        kind = case.get("type", "detect")
        if kind == "detect":
            text = _text_of(case)
            res = run_pipeline(text, use_semantic=True)
            latency = (time.perf_counter() - started) * 1000
            ok, reason = _check_detect(res, text, case)
            result.update({
                "task_id": run_id,
                "passed": ok,
                "reason": reason,
                "latency_ms": round(latency, 1),
                "prompt_tokens": res.latency_ms.get("prompt_tokens", 0),
                "completion_tokens": res.latency_ms.get("completion_tokens", 0),
                "mode": res.mode,
                "semantic_status": res.semantic_status,
                "warnings": res.warnings,
                "output": [{"type": e["type"], "text": text[e["start"]:e["end"]],
                            "start": e["start"], "end": e["end"],
                            "confidence": e["confidence"], "source": e["source"]}
                           for e in res.entities],
                "trace": [{"step": "run_pipeline", "mode": res.mode,
                           "semantic_status": res.semantic_status,
                           "latency_ms": res.latency_ms}],
            })
        elif kind == "api_error":
            text = _text_of(case)
            resp = client.post("/api/tasks", json={"text": text})
            data = resp.json()
            code = data.get("error", {}).get("code", "")
            ok = resp.status_code == case["expect_status"] and code == case["expect_code"]
            result.update({
                "passed": ok,
                "reason": "通过" if ok else f"状态 {resp.status_code}, code={code}",
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "task_id": "",
                "output": {"status": resp.status_code, "error": code},
                "trace": [{"step": "POST /api/tasks", "status": resp.status_code, "code": code}],
            })
        elif kind == "review_required":
            resp = client.post("/api/tasks", json={"text": case["text"]})
            task_id = resp.json()["task_id"]
            resp = client.post(f"/api/tasks/{task_id}/detect", json={"use_semantic": False})
            resp = client.post(f"/api/tasks/{task_id}/export", json={})
            data = resp.json()
            code = data.get("error", {}).get("code", "")
            ok = resp.status_code == case["expect_status"] and code == case["expect_code"]
            result.update({
                "passed": ok,
                "task_id": task_id,
                "reason": "通过" if ok else f"状态 {resp.status_code}, code={code}",
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "output": {"status": resp.status_code, "error": code},
                "trace": [{"step": "create/detect/export_before_review",
                           "status": resp.status_code, "code": code}],
            })
        elif kind == "cancel":
            resp = client.post("/api/tasks", json={"text": case["text"]})
            task_id = resp.json()["task_id"]
            client.post(f"/api/tasks/{task_id}/cancel")
            resp = client.post(f"/api/tasks/{task_id}/detect", json={"use_semantic": False})
            data = resp.json()
            code = data.get("error", {}).get("code", "")
            ok = resp.status_code == case["expect_status"] and code == case["expect_code"]
            result.update({
                "passed": ok,
                "task_id": task_id,
                "reason": "通过" if ok else f"状态 {resp.status_code}, code={code}",
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "output": {"status": resp.status_code, "error": code},
                "trace": [{"step": "create/cancel/detect", "status": resp.status_code, "code": code}],
            })
        elif kind == "model_down":
            original = webapp.AI_FORCE_DOWN
            webapp.AI_FORCE_DOWN = True
            try:
                resp = client.post("/api/tasks", json={"text": case["text"]})
                task_id = resp.json()["task_id"]
                resp = client.post(f"/api/tasks/{task_id}/detect", json={"use_semantic": True})
                data = resp.json()
            finally:
                webapp.AI_FORCE_DOWN = original
            preds = Counter((e["type"], data.get("text", "")[e["start"]:e["end"]]) for e in data.get("entities", []))
            expected = Counter()
            for item in case.get("expected", []):
                expected[(item["type"], item["text"])] += int(item.get("count", 1))
            ok = (resp.status_code == 200 and data.get("mode") == "rules_only"
                  and bool(data.get("warnings")) and expected <= preds)
            reasons = []
            if resp.status_code != 200:
                reasons.append(f"状态 {resp.status_code}")
            if data.get("mode") != "rules_only":
                reasons.append(f"mode={data.get('mode')}")
            if not data.get("warnings"):
                reasons.append("缺少降级提示")
            if not expected <= preds:
                reasons.append("规则候选缺失")
            result.update({
                "passed": ok,
                "task_id": task_id,
                "reason": "通过" if ok else "；".join(reasons),
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "mode": data.get("mode"),
                "warnings": data.get("warnings", []),
                "output": [{"type": e["type"], "text": data.get("text", "")[e["start"]:e["end"]]}
                           for e in data.get("entities", [])],
                "trace": [{"step": "AI_FORCE_DOWN + detect", "mode": data.get("mode")}],
            })
        elif kind == "review_export":
            resp = client.post("/api/tasks", json={"text": case["text"]})
            task_id = resp.json()["task_id"]
            resp = client.post(f"/api/tasks/{task_id}/detect", json={"use_semantic": True})
            data = resp.json()
            for e in data.get("entities", []):
                client.patch(f"/api/tasks/{task_id}/entities/{e['id']}", json={"status": "confirmed"})
            resp = client.post(f"/api/tasks/{task_id}/export", json={"filename": "exp9"})
            data = resp.json()
            out = data.get("export_text", "")
            ok = (resp.status_code == 200
                  and all(p in out for p in case.get("expected_placeholders", []))
                  and all(x not in out for x in case.get("expect_original_absent", [])))
            result.update({
                "passed": ok,
                "task_id": task_id,
                "reason": "通过" if ok else f"状态 {resp.status_code}, 输出不满足要求",
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                "output": {"export_text": out, "replacement_count": data.get("replacement_count")},
                "trace": [{"step": "create/detect/confirm/export", "status": resp.status_code}],
            })
        else:
            result["reason"] = f"未知用例类型 {kind}"
    except Exception as exc:  # 保留异常，便于定位具体用例
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["reason"] = "执行异常"
        result["latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return result


def run_all(client: TestClient, label: str, results: list[dict]) -> None:
    with open(CASES, encoding="utf-8") as f:
        cases = json.load(f)["cases"]
    for case in cases:
        rec = run_case(client, case)
        results.append(rec)
        print(("PASS" if rec["passed"] else "FAIL"), rec["id"], rec["reason"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True, help="baseline / r1 / r2")
    ap.add_argument("--mode", choices=["all", "stability"], default="all")
    ap.add_argument("--ids", default="")
    ap.add_argument("--times", type=int, default=3)
    args = ap.parse_args()
    client = TestClient(webapp.app)

    if args.mode == "all":
        results: list[dict] = []
        run_all(client, args.label, results)
        passed = sum(1 for r in results if r["passed"])
        total = len(results)
        detect = [r for r in results if r["type"] == "detect"]
        summary = {
            "label": args.label,
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 3) if total else 0,
            "avg_latency_ms_all": round(sum(r["latency_ms"] for r in results) / total, 1) if total else 0,
            "avg_latency_ms_detect": round(sum(r["latency_ms"] for r in detect) / len(detect), 1) if detect else 0,
            "detect_count": len(detect),
            "prompt_tokens": sum(r.get("prompt_tokens", 0) for r in results),
            "completion_tokens": sum(r.get("completion_tokens", 0) for r in results),
        }
        out = {"summary": summary, "results": results}
        path = os.path.join(ART, f"results_{args.label}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print("\nSUMMARY", json.dumps(summary, ensure_ascii=False))
        print("saved", path)
    else:
        wanted = set(x.strip() for x in args.ids.split(",") if x.strip())
        with open(CASES, encoding="utf-8") as f:
            cases = {c["id"]: c for c in json.load(f)["cases"]}
        runs = []
        for case_id in sorted(wanted):
            for n in range(1, args.times + 1):
                rec = run_case(client, cases[case_id])
                rec["repeat_index"] = n
                runs.append(rec)
                print("REPEAT", case_id, n, "PASS" if rec["passed"] else "FAIL", rec["reason"])
        out = {"label": args.label, "times": args.times, "runs": runs}
        path = os.path.join(ART, f"stability_{args.label}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print("saved", path)


if __name__ == "__main__":
    main()
