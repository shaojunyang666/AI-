"""工具接口测试：正确/错误参数、白名单、幂等与人工确认。"""
from __future__ import annotations

from app.detectors.rule_detector import RuleDetector
from app.store import TaskStore
from app.agent.schemas import ToolCall
from app.agent.tools import ToolExecutor

SAMPLE = (
    "联系人张伟，手机号13800138000，邮箱zhang@example.com，"
    "身份证号11010519491231002X。张伟稍后会再次联系。"
)


def make_executor(confirm=None) -> ToolExecutor:
    store = TaskStore()
    detector = RuleDetector()
    return ToolExecutor(store, detector, confirm_handler=confirm)


def test_detect_correct_params():
    ex = make_executor()
    task = ex.store.create(SAMPLE)
    r = ex.execute(ToolCall("c1", "detect_entities", {"task_id": task.id}))
    assert r.ok
    types = [e["type"] for e in r.data["entities"]]
    assert types == ["PHONE", "EMAIL", "ID_CARD"]
    # 返回结果不含原文值，只有类型与跨度
    for e in r.data["entities"]:
        assert set(e.keys()) == {"id", "type", "start", "end", "confidence", "source"}


def test_detect_missing_task_id():
    ex = make_executor()
    r = ex.execute(ToolCall("c1", "detect_entities", {}))
    assert not r.ok
    assert r.error["code"] == "INVALID_ARGUMENTS"


def test_unknown_tool_rejected():
    ex = make_executor()
    r = ex.execute(ToolCall("c1", "dangerous_shell", {"cmd": "rm -rf /"}))
    assert not r.ok
    assert r.error["code"] == "UNKNOWN_TOOL"


def test_invalid_entity_type():
    ex = make_executor()
    task = ex.store.create(SAMPLE)
    r = ex.execute(ToolCall("c1", "detect_entities",
                            {"task_id": task.id, "entity_types": ["BANK_CARD"]}))
    assert not r.ok
    assert r.error["code"] == "INVALID_ARGUMENTS"


def test_task_not_found():
    ex = make_executor()
    r = ex.execute(ToolCall("c1", "detect_entities", {"task_id": "nope"}))
    assert not r.ok
    assert r.error["code"] == "TASK_NOT_FOUND"


def test_apply_redaction_idempotent():
    ex = make_executor(confirm=lambda s, t: True)
    task = ex.store.create(SAMPLE)
    ex.execute(ToolCall("c1", "detect_entities", {"task_id": task.id}))
    r1 = ex.execute(ToolCall("c2", "apply_redaction",
                             {"task_id": task.id, "entity_ids": ["e1", "e2", "e3"]}))
    assert r1.ok and r1.data["newly_redacted"] == 3
    # 重复调用同一批候选，不会重复修改
    r2 = ex.execute(ToolCall("c3", "apply_redaction",
                             {"task_id": task.id, "entity_ids": ["e1", "e2", "e3"]}))
    assert r2.ok
    assert r2.data["newly_redacted"] == 0
    assert r2.data["already_applied"] == 3


def test_apply_redaction_entity_not_found():
    ex = make_executor(confirm=lambda s, t: True)
    task = ex.store.create(SAMPLE)
    ex.execute(ToolCall("c1", "detect_entities", {"task_id": task.id}))
    r = ex.execute(ToolCall("c2", "apply_redaction",
                            {"task_id": task.id, "entity_ids": ["e99"]}))
    assert not r.ok
    assert r.error["code"] == "ENTITY_NOT_FOUND"


def test_apply_redaction_confirmation_reject():
    ex = make_executor(confirm=lambda s, t: False)
    task = ex.store.create(SAMPLE)
    ex.execute(ToolCall("c1", "detect_entities", {"task_id": task.id}))
    r = ex.execute(ToolCall("c2", "apply_redaction",
                            {"task_id": task.id, "entity_ids": ["e1"]}))
    assert not r.ok
    assert r.error["code"] == "CONFIRMATION_REJECTED"
    assert ex.store.get(task.id).redacted_text is None


def test_apply_redaction_confirmation_timeout():
    ex = make_executor(confirm=lambda s, t: None)
    task = ex.store.create(SAMPLE)
    ex.execute(ToolCall("c1", "detect_entities", {"task_id": task.id}))
    r = ex.execute(ToolCall("c2", "apply_redaction",
                            {"task_id": task.id, "entity_ids": ["e1"]}))
    assert not r.ok
    assert r.error["code"] == "CONFIRMATION_TIMEOUT"
