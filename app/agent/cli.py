"""命令行入口：python -m app.agent.cli

示例（离线 Mock，自动同意脱敏）：
    python -m app.agent.cli --mock --auto-confirm yes \
        --text "联系人张伟，手机号13800138000，邮箱zhang@example.com。"

真实模型（需在 .env 配置 LLM_API_KEY）：
    python -m app.agent.cli --text "..." --instruction "检测并脱敏..."
"""
from __future__ import annotations

import argparse
import json
import sys


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="隐私脱敏 Agent 运行时 Harness")
    p.add_argument("--text", required=True, help="待处理文本")
    p.add_argument("--instruction", default="检测并脱敏手机号、邮箱、身份证号")
    p.add_argument("--mock", action="store_true", help="使用确定性 Mock 模型（无需 API Key）")
    p.add_argument("--auto-confirm", choices=["yes", "no"], default=None,
                   help="跳过交互，自动同意或拒绝脱敏确认")
    p.add_argument("--max-steps", type=int, default=8)
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    from .harness import Harness
    from .llm import LLMClient, PolicyMockLLM
    from .schemas import AgentConfig

    config = AgentConfig(max_steps=args.max_steps)

    if args.mock:
        llm = PolicyMockLLM()
    else:
        llm = LLMClient()

    def confirm(summary: str, timeout: float) -> bool | None:
        print("\n".join(["", "=" * 50, summary, "=" * 50]))
        if args.auto_confirm == "yes":
            print("已自动同意。")
            return True
        if args.auto_confirm == "no":
            print("已自动拒绝。")
            return False
        ans = input("是否执行？(y/N) ").strip().lower()
        return ans in ("y", "yes")

    harness = Harness(llm=llm, config=config, confirm_handler=confirm)
    result = harness.run(args.text, args.instruction)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
