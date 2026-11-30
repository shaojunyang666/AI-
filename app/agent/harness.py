"""运行时 Harness：上下文组织、工具分发、结果检查、停止控制与日志记录。

Harness 是组织模型与工具运行的外围程序：
- 任务输入：创建临时任务，写入用户消息；
- 上下文：维护 system/user/assistant/tool 消息序列；
- 执行：驱动 Agent 循环，执行工具分发、参数与权限检查；
- 结果检查：模型给出最终回答后，由程序独立校验成功标准；
- 停止控制：最大步数、模型/工具超时、总时限、重试上限均由程序执行；
- 日志：记录运行编号、步骤、工具、结果、错误、耗时与最终状态。
"""
from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from ..detectors.rule_detector import RuleDetector
from ..store import TaskStore
from .agent import Agent, AgentStopped
from .logger import RunLogger
from .schemas import AgentConfig
from .tools import TOOL_SCHEMAS, ToolExecutor

SYSTEM_PROMPT = """你是"AI 对话与文档隐私脱敏助手"的脱敏执行 Agent。
你只能通过给定工具完成任务，按以下步骤：
1. 先用 detect_entities 检测任务文本中的敏感信息（手机号、邮箱、身份证号）。
2. 需要时可调用 get_task_summary 查看任务状态。
3. 用 apply_redaction 对选定候选项执行脱敏替换（该操作需要用户人工确认）。

规则：
- 只调用白名单中的工具，不要编造工具名或参数。
- 工具返回错误时，根据错误信息修正参数后重试，但不要无限重试。
- 脱敏替换会修改任务内存中的文本，且必须经过用户确认。
- 完成脱敏后给出最终回答，总结检测到并脱敏了哪些类型、各多少项。
- 不要声称"文档绝对安全"；规则检测可能遗漏姓名、地址等语义信息。"""


class Harness:
    def __init__(
        self,
        llm=None,
        store: TaskStore | None = None,
        confirm_handler: Callable[[str, float], bool | None] | None = None,
        config: AgentConfig | None = None,
        logger: RunLogger | None = None,
        run_dir: str = "logs",
    ) -> None:
        self.llm = llm
        self.store = store or TaskStore()
        self.detector = RuleDetector()
        self.config = config or AgentConfig()
        self.confirm_handler = confirm_handler
        self.logger = logger or RunLogger(run_dir)
        self.tools = ToolExecutor(
            self.store, self.detector, confirm_handler, self.config.tool_timeout_seconds
        )

    def run(self, text: str, instruction: str = "检测并脱敏手机号、邮箱、身份证号") -> dict:
        run_id = uuid.uuid4().hex[:10]
        started = time.perf_counter()

        task = self.store.create(text)
        self.logger.log(
            "INFO", "run_started",
            run_id=run_id, task_id=task.id,
            text_length=len(text), instruction=instruction,
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"任务编号：{task.id}\n用户指令：{instruction}"},
        ]

        agent = Agent(self.llm, self.tools, self.config)
        final_answer = None
        steps = []
        stop_reason = "unknown"
        try:
            final_answer, steps, stop_reason = agent.run(messages, TOOL_SCHEMAS)
        except AgentStopped as exc:
            stop_reason = exc.reason
            self.logger.log("WARNING", "agent_stopped", run_id=run_id, reason=exc.reason)

        # 记录每一步
        for step in steps:
            for tc, tr in zip(step.tool_calls, step.tool_results):
                self.logger.log(
                    "INFO", "tool_executed",
                    run_id=run_id, step=step.step_no, tool=tc.name,
                    args=tc.arguments, ok=tr.ok,
                    error_code=(tr.error or {}).get("code"),
                    duration_ms=tr.duration_ms,
                )
            if step.tool_calls:
                self.logger.log(
                    "INFO", "step_finished",
                    run_id=run_id, step=step.step_no,
                    tool_count=len(step.tool_calls), duration_ms=step.duration_ms,
                )

        # 结果检查：不信任模型"已完成"的声称
        check_ok, check_reason = self.check_result(task, instruction)

        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        status = "success" if (check_ok and stop_reason == "final_answer") else "failed"

        self.logger.log(
            "INFO", "run_finished",
            run_id=run_id, task_id=task.id, stop_reason=stop_reason,
            steps=len(steps), duration_ms=duration_ms,
            success_check=check_ok, check_reason=check_reason, status=status,
        )

        return {
            "run_id": run_id,
            "task_id": task.id,
            "status": status,
            "stop_reason": stop_reason,
            "steps": len(steps),
            "final_answer": final_answer,
            "success_check": check_ok,
            "check_reason": check_reason,
            "redacted_text": task.redacted_text,
            "duration_ms": duration_ms,
            "tool_calls": [
                {
                    "step": s.step_no,
                    "name": tc.name,
                    "args": tc.arguments,
                    "ok": tr.ok,
                    "error_code": (tr.error or {}).get("code"),
                }
                for s in steps for tc, tr in zip(s.tool_calls, s.tool_results)
            ],
        }

    def check_result(self, task, instruction: str) -> tuple[bool, str]:
        """按 2.1 的成功标准由程序检查结果。"""
        wants_redact = any(k in instruction for k in ("脱敏", "替换", "打码", "redact"))
        if not wants_redact:
            return task.status in ("detected", "redacted"), "未要求脱敏，仅需完成检测。"

        if task.redacted_text is None:
            return False, "未生成脱敏结果。"

        remaining = self.detector.detect(task.redacted_text)
        if remaining:
            types = sorted({c.type for c in remaining})
            return False, f"脱敏结果仍检出敏感信息：{types}。"

        return True, "脱敏结果中未检出手机号、邮箱、身份证号，成功标准满足。"
