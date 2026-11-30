"""Agent 与 Harness 的数据结构。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    """模型提出的一次工具调用请求。"""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelResponse:
    """一次模型返回：要么带工具调用，要么是最终回答。"""

    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


@dataclass
class ToolResult:
    """工具执行结果。"""

    ok: bool
    data: Any = None
    error: dict | None = None
    duration_ms: float = 0.0

    def to_message(self) -> str:
        payload = {"ok": self.ok}
        if self.ok:
            payload["data"] = self.data
        else:
            payload["error"] = self.error
        return json.dumps(payload, ensure_ascii=False, default=str)


@dataclass
class AgentStep:
    """Agent 循环中的一步（一次模型调用及该步内的工具执行）。"""

    step_no: int
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    duration_ms: float


@dataclass
class AgentConfig:
    """运行限制配置，关键限制由程序执行而非写在提示词中。"""

    max_steps: int = 8                 # 最大模型调用步数
    model_timeout_seconds: float = 20.0  # 单次模型调用超时
    tool_timeout_seconds: float = 10.0   # 单次工具执行超时
    total_timeout_seconds: float = 120.0  # 整体运行时限
    max_model_retries: int = 2          # 模型调用重试上限
    confirmation_timeout_seconds: float = 30.0  # 人工确认等待超时
