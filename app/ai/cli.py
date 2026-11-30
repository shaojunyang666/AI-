"""实验7 原型命令行入口：输入一段文本，输出候选敏感信息。"""
from __future__ import annotations

import argparse
import json

from app.ai.pipeline import run_pipeline


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True, help="待检测文本")
    ap.add_argument("--no-semantic", action="store_true", help="只跑规则基线")
    args = ap.parse_args()

    result = run_pipeline(args.text, use_semantic=not args.no_semantic)
    print("mode:", result.mode)
    print("entities:")
    for e in result.entities:
        value = args.text[e["start"]:e["end"]]
        print(f"  - {e['type']:<8} [{e['start']:>3},{e['end']:>3}) conf={e['confidence']:.2f} "
              f"source={e['source']:<9} {value}")
    if result.warnings:
        print("warnings:")
        for w in result.warnings:
            print("  !", w)
    print("latency_ms:", result.latency_ms)
    print("json:", json.dumps(result.entities, ensure_ascii=False))


if __name__ == "__main__":
    main()
