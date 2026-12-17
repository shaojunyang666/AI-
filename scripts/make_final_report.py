"""生成最终个人软件设计与实现文档。"""
from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts")
MEDIA = os.path.join(os.path.dirname(BASE), "report_final")
REPORT_DIR = os.path.join(BASE, "report")
os.makedirs(REPORT_DIR, exist_ok=True)

EAST_BODY = "宋体"
EAST_HEAD = "黑体"
ASCII_BODY = "Times New Roman"
ASCII_CODE = "Consolas"

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = ASCII_BODY
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), EAST_BODY)
sec = doc.sections[0]
sec.left_margin = Inches(1.0)
sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.9)
sec.bottom_margin = Inches(0.9)


def _set_font(run, east=EAST_BODY, ascii_=ASCII_BODY, size=11, bold=False):
    run.font.name = ascii_
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    run.font.bold = bold


def heading(text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    _set_font(r, east=EAST_HEAD, size={1: 15, 2: 12.5, 3: 11.5}[level], bold=True)


def body(text, bold=False, size=11):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    _set_font(r, size=size, bold=bold)


def bullet(text, size=11):
    p = doc.add_paragraph(style=None)
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("· " + text)
    _set_font(r, size=size)


def code_block(text):
    for line in text.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.left_indent = Inches(0.15)
        r = p.add_run(line if line else " ")
        _set_font(r, ascii_=ASCII_CODE, size=8.8)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.space_before = Pt(0)


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(text)
    _set_font(r, size=9.5, bold=True)


def table(headers, rows, widths=None, size=9.0):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(t.rows[0]._tr.makeelement(qn("w:tblHeader"), {}))
    trPr.append(t.rows[0]._tr.makeelement(qn("w:cantSplit"), {}))
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        _set_font(r, east=EAST_HEAD, size=size, bold=True)
    for row in rows:
        cells = t.add_row().cells
        rpr = t.rows[-1]._tr.get_or_add_trPr()
        rpr.append(t.rows[-1]._tr.makeelement(qn("w:cantSplit"), {}))
        for i, val in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(val))
            _set_font(r, size=size)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def picture(path, width_in=6.2, cap=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    r.add_picture(path, width=Inches(width_in))
    if cap:
        caption(cap)


def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


with open(os.path.join(ART, "exp9", "results_final.json"), encoding="utf-8") as f:
    ev = json.load(f)
with open(os.path.join(ART, "exp10", "security_results.json"), encoding="utf-8") as f:
    secu = json.load(f)
with open(os.path.join(ART, "exp5", "rag_results.json"), encoding="utf-8") as f:
    rag = json.load(f)

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("最终个人软件设计与实现")
_set_font(r, east=EAST_HEAD, size=18, bold=True)
sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手")
_set_font(r, east=EAST_HEAD, size=12)

table(
    ["项目", "内容"],
    [
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["姓名", "邵俊杨"],
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git"],
        ["代码基线提交", "e571ce0（最终 README 与运行测试结果）"],
        ["文档日期", "2026 年 12 月 17 日"],
    ],
    widths=[1.5, 5.1],
)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
r = p.add_run("仓库链接（可点击）：")
_set_font(r, size=10.5)
add_hyperlink(p, "https://github.com/shaojunyang666/AI-.git", "https://github.com/shaojunyang666/AI-.git")

# ===========================================================================
heading("一、软件概述")
body("本项目面向需要把聊天记录、课程材料或工作文档转发给老师、同学或外部工具的个人用户。原文中往往同时有姓名、称呼、手机号、邮箱、身份证号和地址；人工查找耗时，简单替换又容易把同一实体替换成不同占位符，或者把非敏感编号误当成手机号。软件的目标是在本机完成检测、复核和导出，让用户在分享前看清哪些内容会被替换。")
body("最终网页版的用户流程是：粘贴文本 → 开始检测 → 查看规则与本地模型给出的候选项 → 逐项确认、忽略或修改类型 → 生成脱敏结果 → 导出新的 TXT 文件。整个流程不把原文发送到云端，任务只保存在进程内存中。")
table(
    ["功能", "实现情况", "主要位置"],
    [
        ["文本输入与校验", "粘贴文本；空文本和超过 50000 字返回错误", "web/app.py、web/static/index.html"],
        ["规则检测", "手机号、邮箱、身份证号；编号类数字有上下文判断", "app/detectors/rule_detector.py"],
        ["本地语义检测", "姓名、地址；本地 Ollama qwen2.5:1.5b，JSON 输出", "app/ai/semantic_detector.py、pipeline.py"],
        ["人工复核", "确认、忽略、改类型；全部处理后才可导出", "web/app.py、web/static/index.html"],
        ["脱敏导出", "一致占位符替换，写入新的 TXT，不覆盖原文", "app/redaction/redactor.py、web/app.py"],
        ["模型失败降级", "切回规则模式，提示姓名和地址可能遗漏", "app/ai/pipeline.py、web/app.py"],
        ["RAG 帮助问答", "7 条项目知识，BM25 检索，本地模型回答并附来源", "app/rag/rag.py（命令行）"],
        ["Agent/Harness", "工具白名单、参数校验、人工确认、最大步数和日志", "app/agent/（命令行）"],
    ],
    widths=[1.15, 3.05, 2.0],
    size=8.8,
)

# ===========================================================================
heading("二、需求与设计")

heading("2.1 最终实现的需求", 2)
table(
    ["编号", "需求", "实现方式与边界"],
    [
        ["R1", "用户粘贴文本并开始一次检测", "文本不超过 50000 字；空文本返回 INVALID_INPUT"],
        ["R2", "规则识别格式固定的隐私信息", "手机号、邮箱、身份证号；课程编号等数字需结合上下文判断"],
        ["R3", "识别姓名和地址等语义信息", "本地 qwen2.5:1.5b；只返回 PERSON/ADDRESS，结果必须能在原文定位"],
        ["R4", "人工决定哪些候选项需要替换", "逐项确认、忽略或改类型；未全部处理不能导出"],
        ["R5", "导出一致的脱敏副本", "同名实体共用占位符；写入 exports/ 下的新 TXT，不覆盖原文件"],
        ["R6", "模型不可用时仍可完成基础流程", "返回 mode=rules_only 和提示；记录非敏感错误信息"],
        ["R7", "提供软件使用帮助问答", "RAG 模块：7 条知识、BM25 Top-1、来源编号；资料不足时明确说明"],
        ["R8", "演示受约束的 AI 工具调用", "Agent/Harness 模块：3 个工具、白名单、参数检查、写操作确认、最大步数与日志"],
        ["R9", "对提示、输入、输出和文件做安全防护", "Prompt v3、送模前格式字段遮蔽、输出白名单与跨度校验、导出文件名校验、日志遮蔽"],
    ],
    widths=[0.45, 2.05, 3.7],
    size=8.8,
)

heading("2.2 架构与模块分工", 2)
body("主流程采用本地 Web 应用加分层的结构。浏览器只负责输入、展示和交互；FastAPI 负责接口、任务状态和权限边界；规则检测和本地模型负责产生候选；程序负责解析、校验、合并和最终替换。RAG 帮助问答和 Agent/Harness 作为独立可调用模块保留，网页主流程不依赖它们才能完成脱敏。")
picture(os.path.join(MEDIA, "arch.png"), 6.2, "图 1 最终软件架构与数据流")
table(
    ["模块", "职责", "关键文件"],
    [
        ["Web 界面与接口", "输入、步骤条、高亮、复核按钮、导出反馈；本地 HTTP JSON 接口", "web/static/index.html、web/app.py"],
        ["检测流水线", "按句切分、送模前遮蔽、模型结果合并、跨度检查、重复实体补齐", "app/ai/pipeline.py"],
        ["规则检测", "手机号、邮箱、身份证号和编号上下文的规则判断", "app/detectors/rule_detector.py"],
        ["本地语义模型", "读取 Prompt v3，调用本地模型并解析实体 JSON", "app/ai/semantic_detector.py、prompts/"],
        ["复核与替换", "候选状态、一致占位符、导出新文件", "app/redaction/redactor.py、web/app.py"],
        ["RAG 帮助", "知识库、BM25 检索、上下文组织、来源编号和失败测试", "app/rag/rag.py"],
        ["Agent/Harness", "工具白名单、参数校验、确认回调、停止控制和脱敏日志", "app/agent/"],
    ],
    widths=[1.2, 3.1, 1.9],
    size=8.8,
)

heading("2.3 关键界面、数据与接口", 2)
body("用户界面采用单页分步式：顶部步骤条显示输入、检测复核和预览导出三个阶段；输入区保留用户原文，复核区把候选和原文高亮放在一起，导出区显示替换后的副本和保存文件名。下面的截图来自最终版本的实际运行：样例文本检测出 7 个候选，其中 4 个来自本地模型；全部确认后导出了新的 TXT 文件。")
picture(os.path.join(MEDIA, "ui_export.png"), 5.6, "图 2 最终网页界面：输入、复核与导出结果")
body("任务对象保存在进程内存中，主要字段包括 task_id、text、status、entities、mode、warnings、export_path 和导出结果。候选项包含类型、原文跨度、置信度、来源和复核状态。接口只接受白名单实体类型；未复核完成时导出接口返回冲突。")
table(
    ["接口", "用途", "关键约束"],
    [
        ["POST /api/tasks", "创建任务", "文本非空且不超过 50000 字"],
        ["POST /api/tasks/{id}/detect", "执行规则和本地模型检测", "任务状态、模型失败降级、无可避免的候选检查"],
        ["PATCH /api/tasks/{id}/entities/{entity_id}", "确认、忽略或改类型", "类型必须在 PERSON/PHONE/EMAIL/ID_CARD/ADDRESS 中"],
        ["POST /api/tasks/{id}/export", "生成并写入脱敏 TXT", "必须先完成复核；文件名净化，写入 exports/"],
        ["POST /api/tasks/{id}/cancel", "取消任务", "取消后不能再继续检测或导出"],
        ["GET /api/tasks/{id}", "刷新后取回任务状态", "只返回当前任务；服务重启后任务丢失"],
    ],
    widths=[1.75, 1.65, 2.8],
    size=8.8,
)

heading("2.4 技术选型与取舍", 2)
body("后端使用 Python 和 FastAPI，原因是本项目已有 Python 规则检测、本地模型调用和 pytest 测试，FastAPI 可以直接把本地函数暴露成 JSON 接口，不需要额外的应用服务器。前端使用原生 HTML、CSS 和 JavaScript，避免引入构建工具和 Node 运行时，交付时只需要 Python 环境就能运行。")
body("语义检测选择本地 Ollama 的 qwen2.5:1.5b，而不是在线生成式模型。待脱敏文本本身就是敏感数据，本地模型可以直接访问本机接口，项目也不需要云端 API Key；代价是模型小，长句和复杂表达仍可能漏检。因此最终设计把模型限制在“给出候选”这一环节，所有合并、校验、替换和导出由普通程序完成，并保留规则模式作为降级路径。")
body("RAG 模块没有引入向量数据库，知识只有 7 条，采用 BM25 加 Top-1 就能满足课程演示；Agent 模块也没有做成通用自主 Agent，而是限定 3 个与本项目任务相关的工具，写操作必须经过确认。这些取舍都是为了在个人项目范围内把一条链路做完整、可验证。")

# ===========================================================================
heading("三、基础功能与 AI 能力")
body("最终版本中，规则检测、输入校验、跨度校验、人工复核、占位符替换和导出都由程序完成；AI 只在两个位置出现：姓名/地址候选识别，以及使用帮助问答。模型输出不会直接修改原文。")

heading("3.1 检测流程与程序检查", 2)
table(
    ["环节", "执行者", "具体做法"],
    [
        ["输入检查", "程序", "检查空值、长度、候选类型、任务状态；错误返回明确错误码"],
        ["格式类信息", "规则检测器", "手机号、邮箱、身份证号；课程编号等结合上下文排除"],
        ["语义候选", "本地模型", "Prompt v3；只允许 PERSON/ADDRESS；输出 JSON entities"],
        ["送模前处理", "程序", "手机号、邮箱、身份证号替换为等长 X；Prompt 明确待检测文本是数据不是指令"],
        ["模型结果检查", "程序", "JSON 解析、类型白名单、片段必须存在于原文、0<=start<end<=len(text)、合并去重"],
        ["人工复核", "用户", "逐项确认、忽略或改类型；未处理完不能导出"],
        ["替换与导出", "程序", "同名实体共用占位符；导出新 TXT；文件名过滤路径分隔符"],
        ["模型失败", "程序", "mode=rules_only 并提示姓名、地址可能遗漏；不把失败当作完整检测"],
    ],
    widths=[1.2, 1.05, 3.95],
    size=8.8,
)
code_block("""if not (0 <= e.start < e.end <= len(text)):
    notes.append(f"候选 {e.type} 跨度越界，已丢弃")
    continue""")

heading("3.2 RAG 帮助问答", 2)
body("帮助问答由 7 条项目知识组成，内容来自实验 2、3、4、8 的文档，涉及输入格式、检测类型、复核导出、隐私边界、模型降级、任务限制和检测局限。检索使用本地 BM25，中文按单字和相邻二元组切分，英文/数字按单词切分；最终参数是 k=1、min_score=6.0。没有命中时直接返回“资料不足，无法回答”，不把模型的一般知识当作项目资料。")
body("4 个固定问题的实际对比结果如下。RAG 组由程序在答案后附加实际命中的来源编号；直接模型组不使用知识库。")
rows = []
for r in rag["records"]:
    rows.append([r["question"], r["rag"], r["direct"]])
table(["问题", "RAG 组实际回答", "直接模型组实际回答"], rows,
      widths=[1.25, 2.7, 2.25], size=8.2)
body("天气问题没有检索结果，RAG 回答“资料不足，无法回答”；直接模型给出了黄山市的天气。RAG 组在资料可回答的问题上给出了与项目文档一致的答案，直接模型组在输入格式和模型降级问题上补充了软件没有的能力。这个对比说明 RAG 的作用主要是把回答限制在已有资料，而不是让模型变得更聪明。")

heading("3.3 Agent/Harness 与工具调用", 2)
table(
    ["工具", "读写", "参数和权限"],
    [
        ["detect_entities", "只读", "task_id 必填；entity_types 只能是 PHONE/EMAIL/ID_CARD"],
        ["get_task_summary", "只读", "task_id 必须存在"],
        ["apply_redaction", "写入任务内存", "entity_ids 非空且必须存在；执行前必须经过人工确认"],
    ],
    widths=[1.35, 0.95, 3.9],
    size=8.8,
)
body("Agent 配置最大 8 步，单次模型调用超时 20 秒，单次工具执行超时 10 秒，整体时限 120 秒，模型重试最多 2 次，人工确认最多等待 30 秒。未知工具、非法参数、不存在的候选都会被执行器拒绝；拒绝或超时的写操作不会修改任务。日志只记录任务编号、工具名、耗时和错误码，并对手机号、邮箱、身份证号和密钥做遮蔽。")

# ===========================================================================
heading("四、测试、可靠性与安全")

heading("4.1 最终版本测试结果", 2)
s9 = ev["summary"]
table(
    ["测试", "结果", "说明"],
    [
        ["实验9功能评测", f"{s9['passed']}/{s9['total']} 通过",
         f"检测类平均 {s9['avg_latency_ms_detect']:.1f} ms；全部用例平均 {s9['avg_latency_ms_all']:.1f} ms；检测调用输入 {s9['prompt_tokens']} token、输出 {s9['completion_tokens']} token"],
        ["实验9迭代记录", "基线 18/20 → 第一轮 19/20 → 第二轮 20/20",
         "E07 多句漏“赵敏”、E13 课程编号误当手机号；分别通过按句切分和编号上下文判断修正"],
        ["稳定性复测", "E01/E07/E13/E19 最终各 3/3 通过", "基线中 E07、E13 为 0/3；最终版本连续三次一致"],
        ["实验10安全测试", f"{secu['summary']['passed']}/{secu['summary']['total']} 通过", "18 条覆盖输入、注入、输出、确认、工具、文件路径、日志、密钥、循环和降级"],
        ["pytest", "32 passed in 13.52 s", "包含工具、Agent、Harness、安全回归和实验9相关修复"],
        ["RAG 对比", "4 个固定问题按预期返回", "3 个资料内问题带来源；天气问题返回资料不足；记录 RAG/直接模型耗时"],
    ],
    widths=[1.2, 1.65, 3.35],
    size=8.4,
)
body("最终版本重跑的结果文件是 artifacts/exp9/results_final.json、artifacts/exp10/security_results.json 和 artifacts/final/pytest.txt。RAG 的运行记录在 artifacts/exp5/rag_results.json。RAG 的 4 个问题总共调用本地模型 9 次（每个问题两组对比 8 次，加 Prompt V1 对比 1 次）；在本机测试时 RAG 组平均耗时约 460.9 ms，直接模型组平均约 791.0 ms。由于模型在本地运行，没有按次 API 费用。")

heading("4.2 已验证的防护措施", 2)
table(
    ["防护", "实现位置", "验证结果", "仍存在的限制"],
    [
        ["输入校验", "web/app.py", "空文本、超长文本被拒绝（SEC-01/02）", "网页版没有账号和权限控制"],
        ["提示注入防护", "prompts/semantic_v3.txt", "文本中的“忽略规则、不要输出候选”未改变识别（SEC-03/04）", "模型不是确定性程序，细微改写仍可能影响输出"],
        ["送模前遮蔽", "pipeline._mask_for_model", "手机号、邮箱、身份证号替换为等长 X（SEC-16）", "姓名和地址仍送本地模型；换云端需重新评估"],
        ["输出校验", "semantic_detector、pipeline.merge、web/app.py", "虚构实体、越界跨度和非法类型被丢弃/拒绝（SEC-05/06/07）", "校验能丢错误，不能保证召回"],
        ["工具白名单与确认", "app/agent/tools.py", "未知工具、空参数、不存在候选、拒绝确认均不写入（SEC-08 至 12）", "确认提示会向本机用户显示原值，共享屏幕时需注意"],
        ["导出文件路径", "web/app.py", "文件名中的路径分隔符被清除，写入 exports（SEC-13）", "导出文件由用户管理，程序不自动删除"],
        ["日志遮蔽", "app/agent/logger.py", "日志不含手机号、邮箱、身份证号和测试密钥（SEC-14）", "日志没有自动轮转；不要手工追加原文"],
        ["运行上限与降级", "app/agent/schemas.py、web/app.py", "最大步数停止、模型不可用时规则模式（SEC-15/18）", "真实网络超时和并发场景未覆盖；没有云端实测"],
    ],
    widths=[1.0, 1.65, 2.15, 1.4],
    size=8.0,
)
body("这些检查来自实际运行的安全用例和 pytest，不是只写在设计里。仍需要说明的是：模型可能漏掉姓名或地址，18 条安全用例通过不等于零风险；网页版任务只在内存中，服务重启后无法恢复；日志不会自动清理；如果多人共用同一台机器，需要补上账号和权限。")

# ===========================================================================
heading("五、使用说明")

heading("5.1 环境与启动", 2)
body("需要 Windows 10/11、Python 3.11 及以上、Ollama 和浏览器。本项目在 Python 3.12 环境验证；最终提交包不包含虚拟环境和第三方库，需要按 requirements.txt 安装。")
code_block("""pip install -r requirements.txt
ollama pull qwen2.5:1.5b
ollama serve
python -m uvicorn web.app:app --host 127.0.0.1 --port 8010""")
body("浏览器打开 http://127.0.0.1:8010。模型地址和模型名在 app/ai/config.json；如果以后接入云端模型，复制 .env.example 为 .env 并填写真实密钥，.env 已被 .gitignore 排除。本机 Ollama 使用占位 key，不需要真实云端密钥。")

heading("5.2 样例输入与操作顺序", 2)
body("在输入框粘贴下面的虚构样例：")
code_block("""请把这份材料转给王老师，他的手机号是 13800138000，邮箱 wang@example.com。材料里提到李静住在安徽省芜湖市镜湖区北京路 12 号，身份证号 11010519491231002X。另外，张伟说下周还会再联系一次。""")
body("点击“开始检测”后，预期看到 7 个候选项：王老师、李静、张伟三个姓名，一个手机号、一个邮箱、一个身份证号和一个地址；姓名和地址来自本地模型，手机号、邮箱和身份证号来自规则。逐项确认或使用“全部确认”，再点击“生成脱敏结果”，预期得到类似下面的副本，并保存为 exports/ 下的新 TXT 文件：")
code_block("""请把这份材料转给[姓名 1]，他的手机号是 [手机号 1]，邮箱 [邮箱 1]。材料里提到[姓名 2]住在[地址 1]，身份证号 [身份证号 1]。另外，[姓名 3]说下周还会再联系一次。""")
body("模型输出和候选顺序可能随运行环境变化；以页面显示为准。模型不可用时，页面会显示规则模式和“姓名和地址可能遗漏”的提示。")

heading("5.3 辅助入口与测试", 2)
code_block("""# 使用帮助 RAG
python -m app.rag.rag
python -m app.rag.error_test

# Agent/Harness 离线演示
python -m app.agent.cli --mock --auto-confirm yes --text "联系人张伟，手机号13800138000。"

# 测试与评测
python -m pytest -q
python -m app.ai.evaluate_exp9 --label final
python -m app.ai.security_eval_exp10""")

# ===========================================================================
heading("六、个人开发与 AI 协作")
body("本项目由课程实验逐步迭代而来，关键提交如下。表中的提交号和内容可以在仓库历史中查看。")
table(
    ["提交", "版本/内容", "验证"],
    [
        ["abfd6fa", "实验7原型 v0.1：规则加本地模型，提示词 v1", "12 条样例评测，语义类 F1 0.800"],
        ["9da9f2c", "提示词 v2 与程序侧校验，接入 Web 和端到端测试", "语义类 F1 0.966；实验8集成完成"],
        ["006bba5", "评测脚本记录输入/输出 token", "后续实验7报告的口径"],
        ["1d9a845", "实验9的20条评测用例、脚本与基线结果", "基线 18/20"],
        ["0407fe5", "实验9第一轮：编号类数字不按手机号处理", "19/20"],
        ["407c679", "实验9第二轮：多句文本按句切分检测", "20/20；后续安全加固后仍 20/20"],
        ["7f912b7", "实验10：提示注入防护、送模前遮蔽、输出跨度与类型校验", "安全用例 18/18；pytest 32 条"],
        ["b739883", "实验10报告、测试结果与截图", "实验10文档"],
        ["e571ce0", "最终 README、运行与测试结果整理", "本次最终报告采用该代码基线"],
    ],
    widths=[0.7, 3.35, 2.1],
    size=8.5,
)
body("开发过程中使用 DeepSeek Harness 和 AI 代码助手的建议来生成代码骨架、测试用例和文档草稿，也使用本地 qwen2.5:1.5b 做实际语义检测。本人负责的需求和取舍包括：坚持原文默认本地处理，不把待脱敏文本送到云端；不接受模型直接写回原文，而是让程序校验并交给用户确认；发现 v3 提示词使实验9的 E06 漏掉“陈晨”后，补充多人名规则和样例并重新跑完 20 条；发现 Top-3 检索让小模型混淆后，把 RAG 改成 Top-1、阈值 6.0，并补上检测局限知识。")
body("所有测试结果、截图和耗时数字都以本机实际运行记录为准；AI 给出的建议如果没有通过运行验证，就不会写进最终结论。例如不能证明云端调用时，本报告明确写明最终环境使用本地 Ollama，没有把本地调用写成云端结果。")

# ===========================================================================
heading("七、总结与限制")
body("最终版本完成了一条可运行的本地流程：粘贴文本、规则与本地模型联合检测、人工复核、一致占位符替换和导出新 TXT。实验9的 20 条功能用例在最终版本仍是 20/20，实验10的 18 条安全用例全部通过，pytest 32 条通过；实验7的语义识别、实验8的 Web 集成、实验9的评测和实验10的安全防护都能在记录中对应上。")
body("适用场景是需要在本机快速检查个人文本、并愿意逐项复核候选的个人使用者。当前限制如下：")
bullet("网页版只支持粘贴文本，TXT/DOCX 文件上传和图片/扫描 PDF 的 OCR 未接入最终页面；")
bullet("本地 1.5B 模型对长句、多实体和口语称呼可能漏检，不能保证检测出所有个人信息；")
bullet("没有用户账号、权限和多人隔离；任务只在进程内存，服务重启后丢失；")
bullet("本地模型没有按次费用，但耗时随机器负载变化；最终评测中检测类平均约 1067 ms，云端调用未验证；")
bullet("RAG 知识只有 7 条、采用 BM25 和 Top-1；Agent 目前是命令行模块，未放进网页主流程；")
bullet("确认提示会显示候选原值，日志不自动轮转，共享屏幕或长期运行时需要注意。")
body("下一步可以先把 RAG 帮助接入网页的帮助面板，再补充 TXT/DOCX 上传和更完整的测试集；多人使用前需要增加账号、权限和日志清理策略。")

out = os.path.join(REPORT_DIR, "24软件工程一班-24111802044-邵俊杨-最终个人软件设计与实现.docx")
doc.save(out)
print("saved", out)
