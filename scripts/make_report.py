"""生成实验6实验报告 DOCX。"""
from __future__ import annotations

import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts")
REPORT_DIR = os.path.join(BASE, "report")
os.makedirs(REPORT_DIR, exist_ok=True)

EAST_BODY = "宋体"
EAST_HEAD = "黑体"
ASCII_BODY = "Times New Roman"
ASCII_CODE = "Consolas"

doc = Document()

# 默认样式
normal = doc.styles["Normal"]
normal.font.name = ASCII_BODY
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), EAST_BODY)


def _set_font(run, east=EAST_BODY, ascii_=ASCII_BODY, size=11, bold=False, color=None):
    run.font.name = ascii_
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)


def heading(text, level=1):
    sizes = {1: 15, 2: 12.5, 3: 11.5}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    _set_font(r, east=EAST_HEAD, ascii_=ASCII_BODY, size=sizes[level], bold=True)
    return p


def body(text, bold=False, size=11, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    if align:
        p.alignment = align
    r = p.add_run(text)
    _set_font(r, size=size, bold=bold)
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    _set_font(r, size=11)
    return p


def code_block(text):
    for line in text.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.left_indent = Inches(0.15)
        r = p.add_run(line if line else " ")
        _set_font(r, east=EAST_BODY, ascii_=ASCII_CODE, size=9.5)
    # 分隔空行
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.space_before = Pt(0)


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    _set_font(r, size=9.5, bold=True)
    return p


def table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        para = hdr[i].paragraphs[0]
        r = para.add_run(h)
        _set_font(r, east=EAST_HEAD, size=10, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            r = para.add_run(str(val))
            _set_font(r, size=10)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t


def picture(path, width_in=6.0, cap=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(path, width=Inches(width_in))
    if cap:
        caption(cap)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ===========================================================================
# 标题
# ===========================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.space_after = Pt(6)
r = title.add_run("实验6：工具调用、Agent 与 Harness 实现")
_set_font(r, east=EAST_HEAD, size=18, bold=True)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手 · 单 Agent + 运行时 Harness")
_set_font(r, east=EAST_HEAD, size=12, bold=False)

# ===========================================================================
# 一、基本信息
# ===========================================================================
heading("一、基本信息")
table(
    ["项目", "内容"],
    [
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["学生姓名", "邵俊杨"],
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["实验名称", "工具调用、Agent 与 Harness 实现"],
        ["文档版本", "V1.0"],
        ["前置文档", "实验2 需求、实验3 架构、实验4 基础功能、实验5 LLM/RAG"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git（本实验仅本地实现）"],
        ["实验日期", "2026 年 11 月 9 日"],
    ],
    widths=[1.6, 5.0],
)

# ===========================================================================
# 二、实验目的
# ===========================================================================
heading("二、实验目的")
for s in [
    "1. 掌握工具接口定义、参数验证、权限边界和结果反馈。",
    "2. 实现一个由模型根据任务和工具结果决定下一步操作、运行状态可查看且能够终止的单 Agent。",
    "3. 编写运行时 Harness，完成上下文组织、工具执行、结果检查、停止控制和日志记录。",
]:
    body(s)

# ===========================================================================
# 三、任务选择与边界
# ===========================================================================
heading("三、任务选择与边界（2.1）")

heading("3.1 任务目标", 2)
body("结合个人软件“AI 对话与文档隐私脱敏助手”，本实验实现一个“脱敏执行 Agent”：接收一段文本和脱敏指令，"
     "由模型决定调用检测、查询、脱敏等工具，程序负责校验并执行工具、回传结果、检查最终输出。")
body("任务目标：给定一段含手机号、邮箱、身份证号的中文文本，Agent 使用工具完成“检测并脱敏”，"
     "最终生成的脱敏文本不再包含上述原始敏感值。原始文本始终保存在本地进程内任务中，不发送给云端模型。")

heading("3.2 可用数据与工具", 2)
bullet("数据：一段虚构的中文样例文本（含姓名、手机号、邮箱、身份证号），仅保存在本地内存任务中。")
bullet("工具：detect_entities（检测）、get_task_summary（查询状态）、apply_redaction（脱敏替换），详见第四节。")

heading("3.3 停止条件与成功标准", 2)
body("停止条件（由程序执行）：模型给出最终回答；达到最大步数 max_steps；单次模型调用超时且重试耗尽；"
     "单次工具执行超时；整体运行超时；人工确认拒绝或超时（该工具不执行）。")
body("成功标准（由程序检查，不信任模型声称）：任务已生成脱敏文本，且对脱敏文本重新运行规则检测器"
     "不再检出手机号、邮箱、身份证号。")

heading("3.4 输入与预期结果", 2)
body("输入文本（虚构样例）：", bold=True)
code_block("联系人张伟，手机号13800138000，邮箱zhang@example.com，身份证号11010519491231002X。张伟稍后会再次联系。")
body("指令：检测并脱敏手机号、邮箱、身份证号。", bold=True)
body("预期脱敏结果：", bold=True)
code_block("联系人张伟，手机号[手机号 1]，邮箱[邮箱 1]，身份证号[身份证号 1]。张伟稍后会再次联系。")
body("预期判断：detect_entities 返回 3 个候选（PHONE/EMAIL/ID_CARD）；apply_redaction 经用户确认后替换 3 项；"
     "程序复查脱敏文本不再检出任何敏感值，成功标准满足。")

heading("3.5 程序预设步骤与模型决定步骤", 2)
bullet("程序预设：任务创建与文本存储、工具白名单与参数校验、工具执行、超时/步数限制、成功标准检查、日志记录。")
bullet("模型决定：何时调用哪个工具、调用参数（如检测哪些类型、脱敏哪些候选）、是否继续调用、最终回答内容。")
bullet("人工确认：apply_redaction 属于修改数据的操作，模型提出后须经用户确认，由程序执行。")

heading("3.6 操作权限边界", 2)
table(
    ["操作", "策略", "说明"],
    [
        ["detect_entities", "自动执行", "只读，无副作用"],
        ["get_task_summary", "自动执行", "只读，无副作用"],
        ["apply_redaction", "必须人工确认", "修改任务内存中的文本，执行前展示操作内容与影响"],
        ["白名单之外的工具", "禁止", "返回 UNKNOWN_TOOL，不执行"],
        ["任意函数名/命令", "禁止", "程序只分发白名单内的工具，不执行模型生成的代码"],
        ["原始文本上传云端", "禁止", "云端模型只收到工具名/参数/结果，不含原文敏感值"],
    ],
    widths=[2.0, 1.4, 3.2],
)

# ===========================================================================
# 四、工具接口与参数约束
# ===========================================================================
heading("四、工具接口与参数约束（2.2）")

heading("4.1 工具清单与 Schema", 2)
table(
    ["工具名", "用途", "输入字段（类型/必填）", "返回结果", "错误信息"],
    [
        ["detect_entities", "规则检测手机号/邮箱/身份证号候选",
         "task_id（string，必填）；entity_types（array[enum]，选填）",
         "候选列表（id/type/start/end/confidence/source）与数量",
         "INVALID_ARGUMENTS、TASK_NOT_FOUND"],
        ["get_task_summary", "查询任务状态与候选统计",
         "task_id（string，必填）",
         "status、字数、候选数量、类型统计",
         "INVALID_ARGUMENTS、TASK_NOT_FOUND"],
        ["apply_redaction", "对选定候选执行一致占位符替换",
         "task_id（string，必填）；entity_ids（array[string]，必填，非空）",
         "脱敏文本、替换数量、待处理数量",
         "INVALID_ARGUMENTS、TASK_NOT_FOUND、ENTITY_NOT_FOUND、CONFIRMATION_REJECTED、CONFIRMATION_TIMEOUT"],
    ],
    widths=[1.3, 1.5, 1.9, 1.5, 1.4],
)
body("detect_entities 的 JSON Schema 如下（用于模型函数调用）：", bold=True)
code_block(
    '{\n'
    '  "type": "function",\n'
    '  "function": {\n'
    '    "name": "detect_entities",\n'
    '    "description": "对指定任务中的文本执行规则检测，返回手机号、邮箱、身份证号候选（仅类型与位置，不含原文值）。只读，不修改数据。",\n'
    '    "parameters": {\n'
    '      "type": "object",\n'
    '      "properties": {\n'
    '        "task_id": {"type": "string", "description": "任务编号"},\n'
    '        "entity_types": {"type": "array",\n'
    '          "items": {"type": "string", "enum": ["PHONE", "EMAIL", "ID_CARD"]}}\n'
    '      },\n'
    '      "required": ["task_id"],\n'
    '      "additionalProperties": false\n'
    '    }\n'
    '  }\n'
    '}'
)

heading("4.2 白名单与参数/访问范围校验", 2)
body("程序维护允许调用的工具白名单，执行前先校验工具名、参数类型、枚举值与任务存在性；"
     "不直接执行模型生成的任意函数名或命令。")
code_block(
    'ALLOWED_TOOL_NAMES = {"detect_entities", "get_task_summary", "apply_redaction"}\n'
    'DATA_MODIFYING_TOOLS = {"apply_redaction"}\n'
    '\n'
    'def validate_tool(name, args):\n'
    '    if name not in ALLOWED_TOOL_NAMES:\n'
    '        return False, {"code": "UNKNOWN_TOOL", "message": f"工具 {name} 不在允许列表中。"}\n'
    '    # 逐工具校验：task_id 非空字符串、entity_types 枚举、entity_ids 非空数组 ...\n'
    '    return True, None'
)
body("访问范围约束：文本只存在于进程内任务，工具只能通过合法 task_id 访问对应任务；"
     "检测类型被限制在 PHONE/EMAIL/ID_CARD 枚举内；候选结果只返回类型与跨度，不回传原文敏感值。")

heading("4.3 超时与数据修改说明", 2)
bullet("detect_entities / get_task_summary：只读，无副作用，重复调用结果一致。")
bullet("apply_redaction：修改任务内存中的文本，最长等待 10 秒；通过 applied_entity_ids 记录已替换候选保证幂等，"
       "重复调用同一批候选不会产生重复修改（already_applied 计数增加而文本不变）。")
bullet("模型单次调用超时 20 秒，最多重试 2 次；整体运行时限 120 秒。")

heading("4.4 接入 Agent 前的工具直接测试", 2)
body("在接入 Agent 前，用 pytest 直接调用工具执行器，验证至少一次正确参数与一次错误参数：")
table(
    ["编号", "调用", "预期结果", "实际结果"],
    [
        ["T-01", "detect_entities(task_id=合法)", "返回 PHONE/EMAIL/ID_CARD 共 3 项，不含原文值", "通过"],
        ["T-02", "detect_entities(缺 task_id)", "返回 INVALID_ARGUMENTS", "通过"],
        ["T-03", "detect_entities(entity_types=['BANK_CARD'])", "返回 INVALID_ARGUMENTS（非法枚举）", "通过"],
        ["T-04", "detect_entities(task_id=不存在)", "返回 TASK_NOT_FOUND", "通过"],
        ["T-05", "dangerous_shell(cmd=...)", "返回 UNKNOWN_TOOL，不执行", "通过"],
        ["T-06", "apply_redaction(同一批候选重复调用)", "第二次 newly_redacted=0，不重复修改", "通过"],
        ["T-07", "apply_redaction 用户拒绝/超时", "返回 CONFIRMATION_REJECTED / CONFIRMATION_TIMEOUT，不修改", "通过"],
    ],
    widths=[0.6, 2.6, 2.6, 0.8],
)

# ===========================================================================
# 五、Agent 循环与状态
# ===========================================================================
heading("五、Agent 循环与状态（2.3）")

heading("5.1 循环图", 2)
body("循环流程为：接收目标 → 模型提出调用请求 → 程序校验并执行工具 → 回传工具结果 → 模型继续或给出最终回答。"
     "图中标出了参数校验（②）、人工确认（③）、停止检查（①）和结果检查（④）的位置。")
picture(os.path.join(ART, "loop_diagram.png"), width_in=6.0, cap="图 1  Agent 循环与运行时 Harness 控制流程")

heading("5.2 函数调用协议", 2)
body("模型采用 OpenAI 兼容的 Chat Completions 函数调用协议：程序下发工具 Schema，模型返回 tool_calls"
     "（工具名 + JSON 参数）或最终回答。真实实现使用 deepseek-chat，离线测试使用确定性 Mock 模型，两者遵循同一协议。"
     "调用请求与工具结果均按接口要求追加到上下文，而不是只打印结果：")
code_block(
    '# 模型请求工具后，把请求与结果都写回 messages\n'
    'messages.append(assistant_tool_message(resp.tool_calls))\n'
    'for tc, r in zip(resp.tool_calls, results):\n'
    '    messages.append({"role": "tool", "tool_call_id": tc.id, "content": r.to_message()})'
)

heading("5.3 限制设置与一步计数", 2)
table(
    ["限制项", "值", "由谁执行"],
    [
        ["最大步数 max_steps", "8", "Agent 循环程序"],
        ["单次模型调用超时", "20 秒", "LLM 客户端"],
        ["模型调用重试上限", "2 次", "Agent 循环程序"],
        ["单次工具执行超时", "10 秒", "工具执行器"],
        ["整体运行时限", "120 秒", "Agent 循环程序"],
        ["人工确认等待", "30 秒", "工具执行器"],
    ],
    widths=[2.4, 1.6, 2.4],
)
body("一步 = 一次模型调用（一个循环迭代）；该步内模型可能同时请求多个工具，统一在该步内执行并回传。"
     "步数、超时、重试与总时限均由程序判断并强制执行，不依赖提示词。")

heading("5.4 成功标准检查", 2)
body("模型给出最终回答后，程序独立检查结果是否满足 3.3 的成功标准，不能仅凭模型声称完成就判定成功：")
code_block(
    'def check_result(self, task, instruction):\n'
    '    if task.redacted_text is None:\n'
    '        return False, "未生成脱敏结果。"\n'
    '    remaining = self.detector.detect(task.redacted_text)\n'
    '    if remaining:\n'
    '        return False, f"脱敏结果仍检出敏感信息：{sorted({c.type for c in remaining})}。"\n'
    '    return True, "脱敏结果中未检出手机号、邮箱、身份证号，成功标准满足。"'
)

# ===========================================================================
# 六、运行时 Harness 设计与实现
# ===========================================================================
heading("六、运行时 Harness 设计与实现（2.4）")
body("将组织模型与工具运行的外围程序作为运行时 Harness，模块职责如下（不拆分为多个独立服务）：")
picture(os.path.join(ART, "harness_diagram.png"), width_in=6.2, cap="图 2  运行时 Harness 模块职责")
table(
    ["职责", "负责模块/函数", "说明"],
    [
        ["任务输入", "Harness.run / TaskStore.create", "创建临时任务，写入用户消息（任务编号 + 指令）"],
        ["上下文组织", "Agent._assistant_tool_message / _tool_message", "维护 system/user/assistant/tool 消息序列"],
        ["执行", "Agent.run / ToolExecutor.execute", "驱动模型↔工具循环，分发工具"],
        ["参数与权限检查", "tools.validate_tool / ToolExecutor.execute", "白名单、Schema、确认与超时"],
        ["结果检查", "Harness.check_result", "独立校验成功标准"],
        ["停止控制", "Agent.run（步数/总时限/重试）", "关键限制由程序执行"],
        ["日志记录", "RunLogger.log / mask_sensitive", "记录运行编号、步骤、结果，日志脱敏"],
    ],
    widths=[1.4, 2.8, 2.4],
)
body("Agent 循环核心控制流程：", bold=True)
code_block(
    'for step_no in range(1, config.max_steps + 1):\n'
    '    if 总时限已超:\n'
    '        return None, steps, "total_timeout"\n'
    '    resp = self._call_model_with_retry(messages, tool_schemas)   # 模型调用 + 重试\n'
    '    if resp.tool_calls:                                          # 模型请求工具\n'
    '        results = [self.tools.execute(tc) for tc in resp.tool_calls]\n'
    '        messages.append(assistant_tool_message(resp.tool_calls)) # 请求加入上下文\n'
    '        for tc, r in zip(resp.tool_calls, results):\n'
    '            messages.append(tool_message(tc.id, r))              # 结果加入上下文\n'
    '        continue\n'
    '    return resp.content, steps, "final_answer"                   # 最终回答\n'
    'return None, steps, "max_steps"'
)
body("工具失败或结果不符合要求时，错误信息（结构化 code/message）回传给模型，由模型进行有限次修正；"
     "若模型仍无法完成或达到限制，则结束任务并说明原因。修改数据的工具执行前经确认门控：")
code_block(
    'if name in DATA_MODIFYING_TOOLS:            # 修改数据需人工确认\n'
    '    decision = self._request_confirmation(name, args)\n'
    '    if decision is False:\n'
    '        return ToolResult(ok=False, error={"code": "CONFIRMATION_REJECTED", ...})\n'
    '    if decision is None:\n'
    '        return ToolResult(ok=False, error={"code": "CONFIRMATION_TIMEOUT", ...})'
)

# ===========================================================================
# 七、失败处理与可观测性
# ===========================================================================
heading("七、失败处理与可观测性（2.5）")

heading("7.1 运行编号与日志", 2)
body("每次运行生成独立 run_id 与 task_id，日志记录时间、调用工具与参数摘要、工具结果、错误类型、执行步数、耗时和最终状态。"
     "日志写入前统一脱敏：手机号、邮箱、身份证号与疑似密钥均被替换为占位标签，不记录原文正文：")
code_block(
    'def mask_sensitive(text):\n'
    '    t = _PHONE_RE.sub("[手机号]", text)\n'
    '    t = _EMAIL_RE.sub("[邮箱]", t)\n'
    '    t = _ID_RE.sub("[身份证号]", t)\n'
    '    return _KEY_RE.sub("[密钥]", t)'
)

heading("7.2 错误处理", 2)
table(
    ["情况", "程序处理", "返回状态与原因"],
    [
        ["参数错误", "工具执行前校验，返回 INVALID_ARGUMENTS，不执行", "错误回传模型，可修正参数重试"],
        ["工具异常", "捕获异常兜底，返回 TOOL_INTERNAL_ERROR，不外抛堆栈", "错误回传模型或结束任务"],
        ["模型/工具超时", "停止等待并返回超时错误；本实验工具均为短时同步调用，无后台残留", "LLM_TIMEOUT / 工具超时"],
        ["达到步数/总时限", "程序停止循环", "stop_reason=max_steps / total_timeout"],
        ["修改数据状态不明", "apply_redaction 幂等，先核对执行结果，不盲目重试", "already_applied 计数表明无重复修改"],
    ],
    widths=[1.7, 3.2, 1.7],
)
body("说明：本实验工具为同步短时调用，超时即返回错误，不产生后台进程；若未来接入异步/长任务，"
     "超时仅代表停止等待，不代表后台已停止，需要在工具层实现真正的取消并核对执行结果后再决定是否重试。")

heading("7.3 人工确认", 2)
body("对需要确认的 apply_redaction，在执行前展示操作内容与影响（候选编号、类型、占位符、原文值、影响说明），"
     "由用户明确同意后执行；拒绝或等待超时则不执行，并把拒绝/超时结果回传给模型。"
     "确认门控由程序执行，不写入日志的确认摘要包含原文值仅展示给本地用户，日志中该部分已被脱敏。")

# ===========================================================================
# 八、测试与结果分析
# ===========================================================================
heading("八、测试与结果分析（2.6）")
body("至少覆盖 5 类情况：正常完成、参数错误、工具异常、达到步数限制、人工确认（同意与拒绝）。"
     "异常与边界情况使用确定性 Mock 模型模拟触发；正常流程使用规则驱动的 Mock 模型实际走通模型↔工具循环"
     "（真实 deepseek-chat 函数调用代码已实现，因本机未配置密钥，提交前需以真实模型复跑一遍，见 8.3）。")

heading("8.1 测试用例与结果", 2)
table(
    ["编号", "类别", "输入/触发方式", "预期行为", "实际结果", "判断依据"],
    [
        ["TC-01", "正常完成", "样例文本 + 脱敏指令，确认=同意", "检测 3 项→确认→替换 3 项→最终回答，成功标准满足",
         "通过", "redacted_text 为[手机号 1][邮箱 1][身份证号 1]，复查无残留"],
        ["TC-02", "参数错误", "模型先传错误 task_id", "返回 TASK_NOT_FOUND，模型修正参数后恢复",
         "通过", "步骤1错误、步骤2成功，最终成功"],
        ["TC-03", "工具异常", "任务仓库读取抛异常", "返回 TOOL_INTERNAL_ERROR，不回传堆栈",
         "通过", "工具结果 code=TOOL_INTERNAL_ERROR"],
        ["TC-04", "步数限制", "模型持续调用工具不结束，max_steps=3", "程序在第 3 步停止",
         "通过", "stop_reason=max_steps，steps=3"],
        ["TC-05", "人工确认-同意", "apply_redaction 确认返回 True", "执行替换",
         "通过", "redacted_text 生成，success_check=True"],
        ["TC-06", "人工确认-拒绝", "apply_redaction 确认返回 False", "不执行，回传 CONFIRMATION_REJECTED",
         "通过", "redacted_text=None，success_check=False"],
        ["TC-07", "日志脱敏", "正常流程后检查日志", "日志不含手机号/邮箱/身份证号",
         "通过", "日志中仅出现占位标签，无原文值"],
    ],
    widths=[0.6, 1.0, 1.8, 1.8, 0.6, 1.4],
)
body("自动化测试共 18 项全部通过（pytest，18 passed），覆盖工具接口、Agent 循环与 Harness 三个层次。")

heading("8.2 结果分析", 2)
bullet("任务完成：正常流程中模型按“检测→脱敏→总结”决策，程序执行并独立复核成功标准，结果符合预期。")
bullet("错误反馈：参数错误与工具异常均以结构化错误码回传模型，模型能够据错误信息修正或如实报告，未出现崩溃或堆栈外泄。")
bullet("停止与确认规则：步数限制由程序强制执行；人工确认的同意/拒绝两条路径均按预期生效。")
bullet("若某用例未达预期，可按下述定位：模型决策错误 → 检查系统提示与工具描述；参数错误 → 检查 Schema 与校验；"
       "工具异常 → 检查工具实现与兜底；检查规则 → 检查 check_result；控制流程 → 检查 Agent/Harness 的循环与停止逻辑。")

heading("8.3 局限与改进计划", 2)
bullet("本实验规则检测仅覆盖手机号、邮箱、身份证号；姓名、地址等语义信息仍依赖人工，后续可接入本地 NER 作为新工具。")
bullet("真实模型（deepseek-chat）函数调用代码已实现，但本机未配置 LLM_API_KEY，正常流程以规则驱动 Mock 演示；"
       "提交前需在 .env 配置密钥后以真实模型复跑并记录真实返回与耗时。")
bullet("当前为单 Agent、同步工具；后续可扩展多步骤规划、异步/长任务取消、HTTP 接口化（供 FastAPI 页面调用）与更细粒度的权限策略。")
bullet("人工确认当前在命令行交互式完成；接入网页时需改造为两阶段确认（先返回待确认操作，再提交同意/拒绝）。")

# ===========================================================================
# 九、操作记录
# ===========================================================================
heading("九、操作记录")
body("以下记录均来自本地实际运行，代码、日志与截图统一编号并配文字说明。")

picture(os.path.join(ART, "terminal_normal.png"), width_in=6.4,
        cap="图 3  正常流程执行记录（Mock 模型 + 自动同意确认）。检测 3 项并确认脱敏 3 项，成功标准满足。")
picture(os.path.join(ART, "terminal_log.png"), width_in=6.4,
        cap="图 4  logs/agent.log 脱敏日志。日志只记录任务编号、工具名、参数摘要、错误码、步数与耗时，不含原文敏感值。")

body("参数错误后恢复的执行记录（步骤 1 传错 task_id 返回 TASK_NOT_FOUND，步骤 2 修正后成功）：", bold=True)
code_block(read(os.path.join(ART, "run_param_error.txt")))
caption("图 5  参数错误场景执行记录")

body("达到步数限制的执行记录（模型持续调用 get_task_summary，程序在第 3 步停止）：", bold=True)
code_block(read(os.path.join(ART, "run_max_steps.txt")))
caption("图 6  达到步数限制场景执行记录")

body("工具异常场景执行记录（任务仓库读取抛异常，返回 TOOL_INTERNAL_ERROR）：", bold=True)
code_block(read(os.path.join(ART, "run_tool_exception.txt")))
caption("图 7  工具异常场景执行记录")

body("自动化测试结果：", bold=True)
code_block("$ python -m pytest -q\n"
           "..................                                                       [100%]\n"
           "18 passed in 0.17s")
caption("图 8  pytest 自动化测试结果（18 passed）")

# ===========================================================================
# 十、实验小结
# ===========================================================================
heading("十、实验小结")
body("本实验在“AI 对话与文档隐私脱敏助手”上实现了单 Agent 与运行时 Harness。工具层定义并实现了三个可实际运行的"
     "工具——detect_entities、get_task_summary、apply_redaction，每个工具具有明确的 JSON Schema、输入字段、"
     "返回结果与错误信息；程序维护白名单，执行前校验工具名、参数类型、枚举与任务存在性，绝不执行模型生成的任意函数名或命令。")
body("Agent 采用函数调用协议：模型根据任务目标与工具结果决定下一步，程序负责执行并把调用请求与工具结果按接口要求"
     "追加到上下文。循环由程序限制最大步数、模型/工具超时、总时限与重试上限；模型给出最终回答后，程序独立检查"
     "是否满足成功标准，不信任模型“已完成”的声称。")
body("运行时 Harness 统一负责任务输入、上下文组织、工具分发、参数与权限检查、结果检查、停止控制和日志记录。"
     "修改数据的工具在执行前展示操作内容与影响，经用户明确同意后才执行；拒绝或超时则不执行。每次运行生成独立编号，"
     "日志在写入前对手机号、邮箱、身份证号和密钥做脱敏处理。")
body("测试覆盖正常完成、参数错误、工具异常、步数限制、人工确认（同意与拒绝）五类情况共 18 项，全部通过。"
     "本实验的核心结论是：Agent 的“智能”必须建立在程序强制执行的约束之上——工具白名单、参数校验、人工确认、"
     "停止控制与结果检查缺一不可，只有如此才能保证模型驱动的流程安全、可观测、可终止。")

# ===========================================================================
# 保存
# ===========================================================================
out_docx = os.path.join(REPORT_DIR, "24软件工程一班-24111802044-邵俊杨-实验6-工具调用、Agent与Harness实现.docx")
doc.save(out_docx)
print("saved", out_docx)
