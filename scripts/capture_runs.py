"""捕获实验6的关键运行记录，输出为 UTF-8 文本，用于实验报告。"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from app.agent.harness import Harness
from app.agent.llm import PolicyMockLLM, MockLLM
from app.agent.schemas import AgentConfig

ART = os.path.join(BASE, "artifacts")
os.makedirs(ART, exist_ok=True)

SAMPLE = (
    "联系人张伟，手机号13800138000，邮箱zhang@example.com，"
    "身份证号11010519491231002X。张伟稍后会再次联系。"
)
INSTRUCTION = "检测并脱敏手机号、邮箱、身份证号"


def run_scenario(name: str, confirm_answer, llm=None, text=SAMPLE, instruction=INSTRUCTION,
                 max_steps=8):
    run_dir = os.path.join(BASE, "logs", name)
    shutil.rmtree(run_dir, ignore_errors=True)
    llm = llm or PolicyMockLLM()

    lines: list[str] = []

    def confirm(summary: str, timeout: float):
        lines.append("")
        lines.append("=" * 56)
        lines.append(summary)
        lines.append("=" * 56)
        if confirm_answer is True:
            lines.append(">>> 用户输入：y（同意执行）")
            return True
        if confirm_answer is False:
            lines.append(">>> 用户输入：N（拒绝执行）")
            return False
        lines.append(">>> 等待确认超时，未执行")
        return None

    harness = Harness(llm=llm, config=AgentConfig(max_steps=max_steps),
                      confirm_handler=confirm, run_dir=run_dir)
    result = harness.run(text, instruction)

    lines.append("")
    lines.append("----- 运行结果（JSON）-----")
    lines.append(json.dumps(result, ensure_ascii=False, indent=2))
    transcript = "\n".join(lines) + "\n"

    with open(os.path.join(ART, f"{name}.txt"), "w", encoding="utf-8") as f:
        f.write(transcript)

    # 拷贝日志
    log_src = os.path.join(run_dir, "agent.log")
    if os.path.exists(log_src):
        shutil.copy(log_src, os.path.join(ART, f"{name}.log"))

    print(f"[{name}] saved. status={result['status']} check={result['success_check']}")
    return result


# 1. 正常完成（同意确认）
run_scenario("run_normal", confirm_answer=True)

# 2. 人工确认——拒绝
run_scenario("run_reject", confirm_answer=False)

# 3. 参数错误后恢复（模型先传错 task_id，再修正）
def param_error_llm():
    return MockLLM([
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "bad_id"}}]},
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "__TASK_ID__"}}]},
        {"tool_calls": [{"name": "apply_redaction",
                         "args": {"task_id": "__TASK_ID__", "entity_ids": ["e1", "e2", "e3"]}}]},
        {"content": "已完成检测与脱敏。"},
    ])
run_scenario("run_param_error", confirm_answer=True, llm=param_error_llm())

# 4. 步数限制（模型持续调用工具不结束）
def loop_llm():
    return MockLLM([
        {"tool_calls": [{"name": "get_task_summary", "args": {"task_id": "__TASK_ID__"}}]}
    ] * 20)
run_scenario("run_max_steps", confirm_answer=True, llm=loop_llm(), max_steps=3)

# 5. 工具异常（任务仓库读取抛异常）
class BrokenStore:
    def get(self, task_id):
        raise RuntimeError("disk error")
    def create(self, text):
        return None

from app.detectors.rule_detector import RuleDetector
from app.agent.tools import ToolExecutor
from app.agent.agent import Agent

def tool_exception_llm():
    return MockLLM([
        {"tool_calls": [{"name": "detect_entities", "args": {"task_id": "__TASK_ID__"}}]},
        {"content": "工具执行异常，已停止并说明原因。"},
    ])

# 工具异常场景：直接用 Agent + 会抛异常的 store
def run_tool_exception():
    run_dir = os.path.join(BASE, "logs", "run_tool_exception")
    shutil.rmtree(run_dir, ignore_errors=True)
    detector = RuleDetector()
    tools = ToolExecutor(BrokenStore(), detector, confirm_handler=lambda s, t: True)
    agent = Agent(tool_exception_llm(), tools, AgentConfig(max_steps=4))
    messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "任务编号：abc123\n用户指令：检测"},
    ]
    final, steps, reason = agent.run(messages, __import__("app.agent.tools", fromlist=["TOOL_SCHEMAS"]).TOOL_SCHEMAS)
    lines = [f"final_answer={final}", f"stop_reason={reason}"]
    for s in steps:
        for tc, tr in zip(s.tool_calls, s.tool_results):
            lines.append(f"step={s.step_no} tool={tc.name} ok={tr.ok} "
                         f"error={tr.error}")
    with open(os.path.join(ART, "run_tool_exception.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("[run_tool_exception] saved.")

run_tool_exception()
print("DONE")
