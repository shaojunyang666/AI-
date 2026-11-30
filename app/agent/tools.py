"""工具接口定义、白名单校验、参数校验与执行分发。

只允许调用白名单内的工具；执行前由程序校验工具名、参数和访问范围；
会修改数据的工具在真正执行前必须经过人工确认。
"""
from __future__ import annotations

import time
from typing import Any, Callable

from ..detectors.rule_detector import RuleDetector, Candidate
from ..redaction.redactor import redact, TYPE_LABEL
from ..store import TaskStore, RedactionTask
from .schemas import ToolCall, ToolResult


# ---------------------------------------------------------------------------
# 工具 JSON Schema（用于模型的函数调用协议）
# ---------------------------------------------------------------------------
TOOL_SCHEMAS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "detect_entities",
            "description": (
                "对指定任务中的文本执行规则检测，返回手机号、邮箱、身份证号候选。"
                "结果只包含类型、字符位置和置信度，不包含原文值。只读，不修改数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "任务编号"},
                    "entity_types": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["PHONE", "EMAIL", "ID_CARD"]},
                        "description": "要检测的类型，缺省时检测全部类型",
                    },
                },
                "required": ["task_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_task_summary",
            "description": (
                "查询指定任务的状态、候选列表和各类型数量。只读，不修改数据。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "任务编号"},
                },
                "required": ["task_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "apply_redaction",
            "description": (
                "对任务中指定的候选项执行一致占位符替换，生成脱敏结果。"
                "该操作会修改任务内存中的文本，执行前需要用户人工确认。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "任务编号"},
                    "entity_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要脱敏的候选项编号列表，不能为空",
                        "minItems": 1,
                    },
                },
                "required": ["task_id", "entity_ids"],
                "additionalProperties": False,
            },
        },
    },
]

# 白名单：允许调用的工具名
ALLOWED_TOOL_NAMES: set[str] = {t["function"]["name"] for t in TOOL_SCHEMAS}

# 会修改数据的工具：执行前必须人工确认
DATA_MODIFYING_TOOLS: set[str] = {"apply_redaction"}


class ToolError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# 参数校验（程序侧，不依赖模型输出）
# ---------------------------------------------------------------------------
def _validate_detect_entities(args: dict) -> str | None:
    task_id = args.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        return "参数 task_id 缺失或不是字符串。"
    if "entity_types" in args and args["entity_types"] is not None:
        ets = args["entity_types"]
        if not isinstance(ets, list):
            return "参数 entity_types 必须是数组。"
        for t in ets:
            if t not in RuleDetector.SUPPORTED_TYPES:
                return f"不支持的检测类型：{t}。"
    return None


def _validate_get_task_summary(args: dict) -> str | None:
    task_id = args.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        return "参数 task_id 缺失或不是字符串。"
    return None


def _validate_apply_redaction(args: dict) -> str | None:
    task_id = args.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        return "参数 task_id 缺失或不是字符串。"
    ids = args.get("entity_ids")
    if not isinstance(ids, list) or len(ids) == 0:
        return "参数 entity_ids 必须是非空数组。"
    for i in ids:
        if not isinstance(i, str):
            return "参数 entity_ids 中的元素必须是字符串。"
    return None


_VALIDATORS = {
    "detect_entities": _validate_detect_entities,
    "get_task_summary": _validate_get_task_summary,
    "apply_redaction": _validate_apply_redaction,
}


def validate_tool(name: str, args: dict) -> tuple[bool, dict | None]:
    """返回 (是否通过, 错误对象)。错误对象含 code 与 message。"""
    if name not in ALLOWED_TOOL_NAMES:
        return False, {"code": "UNKNOWN_TOOL", "message": f"工具 {name} 不在允许列表中。"}
    if not isinstance(args, dict):
        return False, {"code": "INVALID_ARGUMENTS", "message": "工具参数必须是 JSON 对象。"}
    msg = _VALIDATORS[name](args)
    if msg:
        return False, {"code": "INVALID_ARGUMENTS", "message": msg}
    return True, None


# ---------------------------------------------------------------------------
# 工具执行器
# ---------------------------------------------------------------------------
class ToolExecutor:
    """校验并执行工具调用，执行权限检查、超时控制和异常兜底。"""

    def __init__(
        self,
        store: TaskStore,
        detector: RuleDetector,
        confirm_handler: Callable[[str, float], bool | None] | None = None,
        tool_timeout: float = 10.0,
    ) -> None:
        self.store = store
        self.detector = detector
        self.confirm_handler = confirm_handler
        self.tool_timeout = tool_timeout

    def execute(self, call: ToolCall) -> ToolResult:
        started = time.perf_counter()
        name = call.name
        args = call.arguments

        ok, err = validate_tool(name, args)
        if not ok:
            return self._finish(started, ToolResult(ok=False, error=err))

        # 权限边界：修改数据的工具需要人工确认
        if name in DATA_MODIFYING_TOOLS:
            decision = self._request_confirmation(name, args)
            if decision is False:
                return self._finish(started, ToolResult(
                    ok=False,
                    error={"code": "CONFIRMATION_REJECTED", "message": "用户拒绝执行该脱敏操作。"},
                ))
            if decision is None:
                return self._finish(started, ToolResult(
                    ok=False,
                    error={"code": "CONFIRMATION_TIMEOUT", "message": "等待用户确认超时，未执行。"},
                ))

        try:
            handler = getattr(self, f"_handle_{name}")
            data = handler(args)
            result = ToolResult(ok=True, data=data)
        except ToolError as exc:
            result = ToolResult(ok=False, error={"code": exc.code, "message": exc.message})
        except Exception as exc:  # 工具内部异常兜底，不外抛堆栈
            result = ToolResult(
                ok=False,
                error={"code": "TOOL_INTERNAL_ERROR", "message": f"工具执行异常：{type(exc).__name__}"},
            )
        return self._finish(started, result)

    # ---- 处理函数 ----
    def _handle_detect_entities(self, args: dict) -> dict:
        task = self._require_task(args["task_id"])
        entity_types = args.get("entity_types")
        candidates = self.detector.detect(task.text, entity_types)
        # 为候选分配稳定编号并保存到任务（不含原文值）
        task.entities = []
        for idx, c in enumerate(candidates, start=1):
            task.entities.append({"id": f"e{idx}", **c.to_dict()})
        if task.status == "created":
            task.status = "detected"
        return {
            "task_id": task.id,
            "mode": "rules_only",
            "count": len(candidates),
            "entities": task.entities,
        }

    def _handle_get_task_summary(self, args: dict) -> dict:
        task = self._require_task(args["task_id"])
        type_counts: dict[str, int] = {}
        for e in task.entities:
            type_counts[e["type"]] = type_counts.get(e["type"], 0) + 1
        return {
            "task_id": task.id,
            "status": task.status,
            "text_length": len(task.text),
            "entity_count": len(task.entities),
            "type_counts": type_counts,
            "applied_count": len(task.applied_entity_ids),
        }

    def _handle_apply_redaction(self, args: dict) -> dict:
        task = self._require_task(args["task_id"])
        ids = args["entity_ids"]
        id_map = {e["id"]: e for e in task.entities}
        for i in ids:
            if i not in id_map:
                raise ToolError("ENTITY_NOT_FOUND", f"候选项 {i} 不存在。")
        # 幂等：已应用的候选不重复替换
        new_ids = [i for i in ids if i not in task.applied_entity_ids]
        base = task.redacted_text if task.redacted_text is not None else task.text
        to_redact = [id_map[i] for i in new_ids]
        new_text, counts = redact(base, to_redact)
        task.redacted_text = new_text
        task.applied_entity_ids.extend(new_ids)
        task.status = "redacted"
        return {
            "task_id": task.id,
            "redacted_text": new_text,
            "newly_redacted": len(new_ids),
            "already_applied": len(ids) - len(new_ids),
            "replacement_count": sum(counts.values()),
            "pending_count": len(task.entities) - len(task.applied_entity_ids),
        }

    # ---- 辅助 ----
    def _require_task(self, task_id: str) -> RedactionTask:
        task = self.store.get(task_id)
        if task is None:
            raise ToolError("TASK_NOT_FOUND", f"任务 {task_id} 不存在或已清除。")
        return task

    def _request_confirmation(self, name: str, args: dict) -> bool | None:
        if self.confirm_handler is None:
            return False
        task = self.store.get(args.get("task_id", ""))
        summary_lines = [f"即将执行工具 {name}："]
        if task is not None:
            id_map = {e["id"]: e for e in task.entities}
            for i in args.get("entity_ids", []):
                e = id_map.get(i)
                if e is None:
                    summary_lines.append(f"  - {i}: (候选项不存在)")
                    continue
                raw = task.text[e["start"]:e["end"]]
                label = TYPE_LABEL.get(e["type"], e["type"])
                summary_lines.append(f"  - {i} [{label}] -> 占位符 (原文值：{raw})")
        summary_lines.append("影响：任务内存中的正文将被替换，操作不可撤销。")
        summary = "\n".join(summary_lines)
        return self.confirm_handler(summary, self.tool_timeout)

    def _finish(self, started: float, result: ToolResult) -> ToolResult:
        result.duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return result
