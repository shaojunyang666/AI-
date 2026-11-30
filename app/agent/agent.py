"""单 Agent 循环：模型提出工具调用 → 程序执行 → 回传结果 → 模型继续或给出最终回答。"""
from __future__ import annotations

import json
import time
from typing import Any

from .llm import LLMClientError, extract_task_id
from .schemas import AgentConfig, AgentStep, ModelResponse, ToolCall, ToolResult
from .tools import ToolExecutor


class AgentStopped(RuntimeError):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class Agent:
    """执行"模型 <-> 工具"循环。一步 = 一次模型调用及其触发的工具执行。"""

    def __init__(self, llm, tools: ToolExecutor, config: AgentConfig) -> None:
        self.llm = llm
        self.tools = tools
        self.config = config

    def run(self, messages: list[dict], tool_schemas: list[dict]):
        """返回 (final_answer, steps, stop_reason)。"""
        steps: list[AgentStep] = []
        overall_start = time.perf_counter()

        for step_no in range(1, self.config.max_steps + 1):
            # 总运行时限检查
            if time.perf_counter() - overall_start > self.config.total_timeout_seconds:
                return None, steps, "total_timeout"

            step_start = time.perf_counter()
            resp = self._call_model_with_retry(messages, tool_schemas)
            step_ms = round((time.perf_counter() - step_start) * 1000, 2)

            if resp.tool_calls:
                results: list[ToolResult] = []
                for tc in resp.tool_calls:
                    results.append(self.tools.execute(tc))
                # 把调用请求与工具结果按接口要求加入上下文
                messages.append(self._assistant_tool_message(resp.tool_calls))
                for tc, r in zip(resp.tool_calls, results):
                    messages.append(self._tool_message(tc.id, r))
                steps.append(AgentStep(step_no, resp.tool_calls, results, step_ms))
                continue

            content = resp.content or ""
            steps.append(AgentStep(step_no, [], [], step_ms))
            return content, steps, "final_answer"

        return None, steps, "max_steps"

    # ---- 上下文组织 ----
    def _assistant_tool_message(self, tool_calls: list[ToolCall]) -> dict:
        return {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments, ensure_ascii=False),
                    },
                }
                for tc in tool_calls
            ],
        }

    def _tool_message(self, tool_call_id: str, result: ToolResult) -> dict:
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result.to_message(),
        }

    def _call_model_with_retry(self, messages, tool_schemas) -> ModelResponse:
        last_exc: LLMClientError | None = None
        for attempt in range(1, self.config.max_model_retries + 1):
            try:
                return self.llm.chat(messages, tool_schemas)
            except LLMClientError as exc:
                last_exc = exc
                if attempt < self.config.max_model_retries:
                    time.sleep(0.2 * attempt)
        raise AgentStopped(f"model_error:{last_exc.code if last_exc else 'unknown'}")
