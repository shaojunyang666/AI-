"""Agent 循环测试：正常流程、参数错误恢复、工具异常、步数限制。"""
from __future__ import annotations

from app.detectors.rule_detector import RuleDetector
from app.store import TaskStore
from app.agent.agent import Agent
from app.agent.llm import MockLLM, PolicyMockLLM
from app.agent.schemas import AgentConfig
from app.agent.tools import TOOL_SCHEMAS, ToolExecutor

SAMPLE = (
    "联系人张伟，手机号13800138000，邮箱zhang@example.com，"
    "身份证号11010519491231002X。张伟稍后会再次联系。"
)


def make_agent(llm, max_steps=8, confirm=None):
    store = TaskStore()
    detector = RuleDetector()
    tools = ToolExecutor(store, detector, confirm_handler=confirm or (lambda s, t: True))
    return Agent(llm, tools, AgentConfig(max_steps=max_steps)), store


def build_messages(task_id, instruction):
    return [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": f"任务编号：{task_id}\n用户指令：{instruction}"},
    ]


def test_normal_flow_policy_mock():
    llm = PolicyMockLLM()
    agent, store = make_agent(llm)
    task = store.create(SAMPLE)
    messages = build_messages(task.id, "检测并脱敏手机号、邮箱、身份证号")
    final, steps, reason = agent.run(messages, TOOL_SCHEMAS)
    assert reason == "final_answer"
    assert final and "脱敏" in final
    assert store.get(task.id).redacted_text is not None
    names = [tc.name for s in steps for tc in s.tool_calls]
    assert names == ["detect_entities", "apply_redaction"]


def test_param_error_recovery():
    turns = [
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "bad"}}]},
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "__TASK_ID__"}}]},
        {"content": "检测完成。"},
    ]
    llm = MockLLM(turns)
    agent, store = make_agent(llm)
    task = store.create(SAMPLE)
    messages = build_messages(task.id, "检测")
    final, steps, reason = agent.run(messages, TOOL_SCHEMAS)
    assert reason == "final_answer"
    assert steps[0].tool_results[0].error["code"] == "TASK_NOT_FOUND"
    assert steps[1].tool_results[0].ok


def test_tool_exception():
    class BrokenStore(TaskStore):
        def get(self, task_id):
            raise RuntimeError("disk error")

    detector = RuleDetector()
    tools = ToolExecutor(BrokenStore(), detector, confirm_handler=lambda s, t: True)
    turns = [
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "__TASK_ID__"}}]},
        {"content": "工具异常，已停止。"},
    ]
    agent = Agent(MockLLM(turns), tools, AgentConfig(max_steps=4))
    messages = [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "任务编号：abc123\n用户指令：检测"},
    ]
    final, steps, reason = agent.run(messages, TOOL_SCHEMAS)
    assert steps[0].tool_results[0].error["code"] == "TOOL_INTERNAL_ERROR"
    assert reason == "final_answer"


def test_max_steps():
    # 模型一直请求工具，永不给出最终回答
    turns = [{"tool_calls": [{"name": "get_task_summary",
                              "args": {"task_id": "__TASK_ID__"}}]}] * 20
    llm = MockLLM(turns)
    agent, store = make_agent(llm, max_steps=3)
    task = store.create(SAMPLE)
    messages = build_messages(task.id, "检测")
    final, steps, reason = agent.run(messages, TOOL_SCHEMAS)
    assert reason == "max_steps"
    assert len(steps) == 3
    assert final is None
