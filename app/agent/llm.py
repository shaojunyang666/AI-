"""模型客户端：真实 deepseek-chat 函数调用 + 确定性 Mock 模型。

两种实现遵循同一协议：chat(messages, tools) -> ModelResponse。
真实实现使用 OpenAI 兼容接口并启用函数调用（tool_calls）；
Mock 实现用于离线测试与演示，不依赖 API Key。
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

from .schemas import ModelResponse, ToolCall


class LLMClientError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class LLMClient:
    """OpenAI 兼容接口客户端（默认 deepseek-chat），支持函数调用。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 20.0,
    ) -> None:
        api_key = api_key or os.getenv("LLM_API_KEY")
        base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
        self.model = model or os.getenv("LLM_MODEL", "deepseek-chat")
        if not api_key:
            raise LLMClientError(
                "LLM_CONFIG_MISSING",
                "未配置 LLM_API_KEY，无法调用云端模型。可改用 --mock 进行离线演示。",
            )
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        from openai import (
            APIConnectionError,
            APITimeoutError,
            APIStatusError,
        )

        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=0.1,
            )
        except APITimeoutError as exc:
            raise LLMClientError("LLM_TIMEOUT", "模型调用超时。") from exc
        except APIConnectionError as exc:
            raise LLMClientError("LLM_CONNECTION_FAILED", "无法连接模型服务。") from exc
        except APIStatusError as exc:
            code = {
                401: "LLM_AUTH_FAILED",
                429: "LLM_RATE_LIMITED",
            }.get(exc.status_code, "LLM_API_ERROR")
            raise LLMClientError(code, f"模型接口返回错误，状态码 {exc.status_code}。") from exc

        msg = resp.choices[0].message
        tool_calls: list[ToolCall] = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                tool_calls.append(ToolCall(tc.id, tc.function.name, args))
        return ModelResponse(content=msg.content, tool_calls=tool_calls)


def extract_task_id(messages: list[dict]) -> str | None:
    """从对话中提取任务编号（由 Harness 写入用户消息）。"""
    for m in messages:
        if m.get("role") in ("user", "system"):
            match = re.search(r"任务编号[：:]\s*([0-9a-fA-F]+)", m.get("content") or "")
            if match:
                return match.group(1)
    return None


class MockLLM:
    """按脚本返回工具调用或最终回答，用于精确的边界/异常测试。"""

    def __init__(self, turns: list[dict]) -> None:
        # turns 元素：{"tool_calls": [{"name","args"}]} 或 {"content": "..."}
        # args 中的 "__TASK_ID__" 会被替换为对话中的真实任务编号。
        self.turns = list(turns)
        self.idx = 0
        self.calls = 0

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        if self.idx >= len(self.turns):
            return ModelResponse(content="已完成处理。", tool_calls=[])
        turn = self.turns[self.idx]
        self.idx += 1
        self.calls += 1
        if "tool_calls" in turn:
            tcs = []
            for i, tc in enumerate(turn["tool_calls"]):
                tcs.append(ToolCall(
                    f"call_{self.calls}_{i}",
                    tc["name"],
                    self._resolve(tc.get("args", {}), messages),
                ))
            return ModelResponse(content=None, tool_calls=tcs)
        return ModelResponse(content=turn.get("content", ""), tool_calls=[])

    def _resolve(self, args: dict, messages: list[dict]) -> dict:
        task_id = extract_task_id(messages)
        out: dict[str, Any] = {}
        for k, v in args.items():
            out[k] = task_id if v == "__TASK_ID__" else v
        return out


class PolicyMockLLM:
    """规则驱动的 Mock 模型：模拟"检测 -> 脱敏 -> 总结"的决策，适配任意文本。"""

    def __init__(self) -> None:
        self.calls = 0

    def chat(self, messages: list[dict], tools: list[dict]) -> ModelResponse:
        self.calls += 1
        task_id = extract_task_id(messages)
        last = self._last_tool_result(messages)
        if last is None:
            return ModelResponse(None, [ToolCall(
                f"call_{self.calls}_1", "detect_entities", {"task_id": task_id},
            )])
        if last.get("ok"):
            data = last.get("data", {})
            if "entities" in data:
                ids = [e["id"] for e in data.get("entities", [])]
                if ids:
                    return ModelResponse(None, [ToolCall(
                        f"call_{self.calls}_1", "apply_redaction",
                        {"task_id": task_id, "entity_ids": ids},
                    )])
                return ModelResponse("未检测到候选敏感信息，无需脱敏。", [])
            if "redacted_text" in data:
                n = data.get("replacement_count", 0)
                return ModelResponse(f"已完成脱敏处理，共替换 {n} 项。", [])
        # 工具返回错误：如实报告，不再继续调用
        err = last.get("error", {})
        return ModelResponse(f"工具执行失败：{err.get('code')} - {err.get('message')}", [])

    def _last_tool_result(self, messages: list[dict]) -> dict | None:
        for m in reversed(messages):
            if m.get("role") == "tool":
                try:
                    return json.loads(m.get("content") or "{}")
                except json.JSONDecodeError:
                    return None
        return None
