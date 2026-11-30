"""生成实验8实验报告 DOCX。"""
from __future__ import annotations

import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(os.path.dirname(BASE), "report_media7")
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
    rpr = run._element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    run.font.bold = bold


def heading(text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    _set_font(r, east=EAST_HEAD, size={1: 15, 2: 12.5}[level], bold=True)


def body(text, bold=False, size=11):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    _set_font(r, size=size, bold=bold)


def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    _set_font(r, size=11)


def code_block(text):
    for line in text.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.left_indent = Inches(0.15)
        r = p.add_run(line if line else " ")
        _set_font(r, ascii_=ASCII_CODE, size=9)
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


def table(headers, rows, widths=None, size=9.5):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(t.rows[0]._tr.makeelement(qn("w:tblHeader"), {}))
    for i, h in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        _set_font(r, east=EAST_HEAD, size=size, bold=True)
    for row in rows:
        cells = t.add_row().cells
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


# ===========================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("实验 8：AI 能力与软件系统集成")
_set_font(r, east=EAST_HEAD, size=18, bold=True)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手 · Web 集成版本")
_set_font(r, east=EAST_HEAD, size=11.5)

heading("一、基本信息")
table(
    ["项目", "内容"],
    [
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["学生姓名", "邵俊杨"],
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["实验名称", "AI 能力与软件系统集成"],
        ["文档版本", "V1.0"],
        ["前置文档", "实验 4 基础功能、实验 7 核心 AI 能力原型"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git"],
        ["实验日期", "2026 年 11 月 30 日"],
    ],
    widths=[1.5, 5.2],
)

heading("二、实验目的")
for s in [
    "1. 将核心 AI 原型接入个人软件的界面、业务和数据层，形成用户可完成的真实任务流程。",
    "2. 处理模型等待过程、会话或任务状态、错误提示、取消、重试和降级等 AI 软件集成问题。",
    "3. 通过端到端测试验证功能、交互、数据和 AI 结果的一致性。",
]:
    body(s)

# ===========================================================================
heading("三、集成边界与接口统一（2.1）")

heading("3.1 原型与基础软件的差异", 2)
body("实验 7 的原型是一个函数：输入文本，返回候选列表。实验 4 的基础软件是一个已经能创建任务、人工复核、导出副本的 Web 应用，"
     "但它只认规则检测的结果。两边要拼在一起，先得把字段和状态对齐，差异见表 3-1。")
table(
    ["项目", "实验 7 原型", "实验 4 基础软件", "统一后"],
    [
        ["输入", "一段文本，函数参数", "POST /api/tasks 提交文本", "任务创建时一次性写入，后续按任务编号引用"],
        ["候选结构", "type/start/end/confidence/source", "type/start/end/confidence/source", "沿用同一结构，追加 id 与 status"],
        ["任务状态", "无状态，单次调用", "created / review_required / exported", "增加 detecting、cancelled，共 6 个状态"],
        ["失败反馈", "返回 status 与 detail", "返回 HTTP 错误体", "统一成 {error:{code,message}}，降级用 warnings 表达"],
        ["人工确认", "无（原型由命令行查看）", "逐项确认/忽略", "保留逐项操作，未处理完禁止导出"],
    ],
    widths=[0.9, 2.0, 1.8, 2.4],
    size=9,
)

heading("3.2 统一后的接口", 2)
table(
    ["方法", "路径", "作用", "主要响应"],
    [
        ["POST", "/api/tasks", "创建任务，校验空值与长度", "task_id、status、char_count"],
        ["POST", "/api/tasks/{id}/detect", "执行规则 + 语义检测", "候选列表、mode、warnings、耗时"],
        ["PATCH", "/api/tasks/{id}/entities/{eid}", "确认、忽略或改类", "更新后的任务详情"],
        ["POST", "/api/tasks/{id}/export", "生成脱敏副本", "替换数量、忽略数量、文件名、脱敏文本"],
        ["POST", "/api/tasks/{id}/cancel", "取消任务", "任务摘要"],
        ["GET", "/api/tasks/{id}", "刷新后恢复", "任务详情（含原文与候选）"],
    ],
    widths=[0.6, 2.2, 1.8, 2.5],
    size=9,
)
body("校验不放在界面上：空文本、超过 5 万字、非法状态迁移都由后端判断并返回错误码，界面只负责展示。"
     "这一点在实验 4 的设计里写过，集成时按它执行，避免有人绕过页面直接调接口。")

heading("3.3 调用关系", 2)
body("图 1 是一次完整任务的调用关系。实线部分是正常路径，右上角的 4a 是模型失败时的分支：流水线不改状态，只把 mode 变为 rules_only 并附 warnings。")
picture(os.path.join(MEDIA, "fig8_integration.png"), 6.2, "图 1 AI 能力与基础软件的集成调用关系")

# ===========================================================================
heading("四、页面与核心用户流程（2.2）")

heading("4.1 入口与输入", 2)
body("页面沿用实验 3 的单页结构，顶部是步骤条，用户始终知道自己在第几步。入口页只做三件事：收文本、显示字数、给出限制说明。"
     "“填入示例”用于演示和自测，不参与实际处理。")
picture(os.path.join(MEDIA, "ui_input.png"), 6.0, "图 2 入口页：粘贴文本并显示字数")

heading("4.2 检测与人工复核", 2)
body("点击检测后，界面显示“检测中…”并禁用按钮；返回后进入第 2 步。左侧原文用不同底色标出候选，右侧逐项列出类型、来源（规则 / 本地模型）、置信度和操作按钮。"
     "来源必须显示出来：同样是“姓名”，用户更愿意相信规则报出的手机号，而对模型报出的姓名会多看一眼。")
picture(os.path.join(MEDIA, "ui_review.png"), 5.5, "图 3 检测与复核页：规则与模型候选并列展示")

heading("4.3 导出与预览", 2)
body("导出页把替换前后的对照放在一起，并给出替换数量、忽略数量和保存的文件名，用户不需要打开文件就能判断结果对不对（图 4）。")
picture(os.path.join(MEDIA, "ui_export.png"), 5.2, "图 4 导出结果：占位符替换与前后对照")

heading("4.4 人机接力", 2)
body("对不确定的结果，界面不替用户做决定：低置信度候选保留“待确认”状态；用户可以先忽略，卡片上会提示“导出前仍可点确认改回”，"
     "操作不会被做成不可逆的。所有候选处理完之前，“生成脱敏结果”按钮保持禁用，旁边固定显示原因，避免用户以为按钮坏了。")

# ===========================================================================
heading("五、状态、会话与数据持久化（2.3）")

heading("5.1 任务状态", 2)
table(
    ["状态", "进入条件", "允许的操作", "离开条件"],
    [
        ["created", "创建任务成功", "检测、取消", "开始检测或被取消"],
        ["detecting", "调用检测接口", "取消（结果到达后丢弃）", "检测返回 / 取消"],
        ["review_required", "检测完成并有候选", "确认、忽略、改类、导出、取消", "导出完成或被取消"],
        ["exported", "导出成功", "只读查看", "结束（可再处理一份）"],
        ["cancelled", "用户取消", "无", "结束，需重新创建任务"],
        ["failed", "接口异常", "重新检测", "重试成功"],
    ],
    widths=[1.1, 1.9, 2.6, 1.5],
    size=9,
)
body("状态迁移全部在后端完成。界面只根据返回的 status 决定显示哪一块，不自己推断状态——否则刷新一次就会和后台对不上。")

heading("5.2 重复提交与取消", 2)
body("两个问题在集成时最容易出错：一是用户连点两次检测，二是任务取消后模型才返回。前者用状态判断挡住：detecting 期间再次调用返回 409 TASK_BUSY；"
     "后者用“代次”解决：任务每次开始检测时 generation 加一，结果写回前比对代次，不一致就丢弃，并返回 discarded=true。")
code_block("""task.generation += 1
generation = task.generation
result = run_pipeline(task.text, use_semantic=use_semantic)
if task.generation != generation or task.status == "cancelled":
    return {"task_id": task.id, "status": "cancelled", "discarded": True, "entities": []}""")

heading("5.3 数据保存与清理", 2)
table(
    ["数据", "是否保存", "保存多久", "说明"],
    [
        ["原文", "仅进程内存", "任务结束或服务重启", "不写数据库，不写日志"],
        ["候选与状态", "仅进程内存", "同上", "刷新页面可恢复，服务重启后需重新检测"],
        ["导出文件", "保存为 TXT", "由用户自行管理", "写入新文件，不覆盖原文件"],
        ["运行日志", "文件", "本地保留", "只记任务编号、数量、耗时、错误码"],
    ],
    widths=[1.2, 1.6, 1.9, 2.4],
    size=9,
)

# ===========================================================================
heading("六、错误提示与降级策略（2.4）")

heading("6.1 错误码与提示", 2)
table(
    ["错误码", "触发条件", "界面提示与后续操作"],
    [
        ["INVALID_INPUT", "文本为空或只有空白", "提示“请先输入或粘贴需要检测的文本”，停留在第 1 步"],
        ["TEXT_TOO_LONG", "超过 50000 字", "提示拆分后重试，不清空已输入内容"],
        ["TASK_BUSY", "检测中重复提交", "提示“正在检测中”，按钮保持禁用"],
        ["REVIEW_INCOMPLETE", "还有候选项未处理就导出", "提示逐项确认或忽略，导出按钮保持禁用"],
        ["TASK_CANCELLED", "取消后继续操作", "提示任务已取消，引导重新创建任务"],
        ["TASK_NOT_FOUND", "任务编号不存在或已清理", "提示重新开始，不显示空白页"],
    ],
    widths=[1.7, 2.2, 2.8],
    size=9,
)

body("图 5 是空输入时的提示。错误显示在当前操作区域，说明原因和下一步，不清空用户已经输入的内容。")
picture(os.path.join(MEDIA, "ui_error.png"), 6.0, "图 5 非法输入时的错误提示")

heading("6.2 降级演示", 2)
body("降级不是写在文档里的承诺，而是可以现场演示的路径。演示时用环境变量关闭语义能力，模拟模型服务不可用，"
     "检测仍然完成，但只返回规则候选，并在页面上方给出黄色提示（图 6）。用户看到的是一句明确的话，而不是转圈或空白。")
picture(os.path.join(MEDIA, "ui_fallback.png"), 5.5, "图 6 语义模型不可用时的降级提示（规则模式）")
body("对应的端到端用例是 test_e2e_07_model_down_falls_back_to_rules：断言 mode 为 rules_only、warnings 非空，且提示里包含“不可用”。")

heading("6.3 重复写入与迟到结果", 2)
body("导出是唯一会“写数据”的操作。为了避免重复点击生成两份文件，exported 状态一旦置上，后续导出请求会被状态判断挡住；"
     "取消后到达的模型结果按 5.2 节的代次丢弃，不进入候选列表，也不会触发任何替换。")

# ===========================================================================
heading("七、端到端测试与缺陷修复（2.5）")

heading("7.1 测试用例", 2)
body("端到端用例共 10 条，覆盖正常流程、非法输入、状态冲突、取消、降级和数据隔离。用例使用 FastAPI 的测试客户端直接打接口，"
     "不依赖浏览器，也不依赖本地模型是否启动（语义链路由实验 7 的评测覆盖）。")
table(
    ["编号", "场景", "前置条件", "操作", "预期结果", "实际"],
    [
        ["E2E-01", "正常流程", "服务启动", "创建 → 检测 → 全部确认 → 导出", "替换 3 处，原文值不残留", "通过"],
        ["E2E-02", "空输入", "无", "提交空白文本", "400 INVALID_INPUT", "通过"],
        ["E2E-03", "超长文本", "无", "提交 50001 字", "400 TEXT_TOO_LONG", "通过"],
        ["E2E-04", "未复核导出", "已检测", "直接导出", "409 REVIEW_INCOMPLETE", "通过"],
        ["E2E-05", "取消后检测", "已取消", "再次检测", "409 TASK_CANCELLED", "通过"],
        ["E2E-06", "忽略候选项", "已检测", "忽略手机号后导出", "原文手机号保留，ignored_count=1", "通过"],
        ["E2E-07", "模型不可用", "降级开关打开", "语义检测", "mode=rules_only 且给出提示", "通过"],
        ["E2E-08", "双任务隔离", "无", "两个任务交错检测", "候选与原文不混用", "通过"],
        ["E2E-09", "任务不存在", "无", "GET 不存在的编号", "404 TASK_NOT_FOUND", "通过"],
        ["E2E-10", "刷新恢复", "已检测", "GET 任务详情", "状态与待确认数量一致", "通过"],
    ],
    widths=[0.7, 1.2, 0.9, 1.9, 2.0, 0.6],
    size=8.5,
)

heading("7.2 测试结果", 2)
body("本地执行 pytest，10 条端到端用例全部通过，加上实验 4—6 的既有单元测试共 28 条，用时 0.72 秒。")
code_block("""PS D:\\project\\privacy-redaction-agent> python -m pytest -q
............................                                             [100%]
28 passed in 0.72s""")

heading("7.3 缺陷记录", 2)
body("集成过程中实际发现并修复了三个缺陷。它们都不是“代码写错”，而是模块之间的假设不一致，正好说明为什么需要端到端测试。")
table(
    ["编号", "现象与影响", "原因", "修复", "复测"],
    [
        ["D-01", "导出的占位符显示成 [PERSON 1]，用户看不懂", "脱敏引擎的类型标签表只有 NAME，没有 PERSON", "补 PERSON / ADDRESS 标签（9da9f2c）", "导出为 [姓名 1]、[地址 1]"],
        ["D-02", "较长文本检测直接降级，语义候选全部丢失", "输出上限 320 token，JSON 被截断后解析失败", "上限提到 512，并增加括号补齐修复（9da9f2c）", "118 字样例检出 7 个候选，无降级"],
        ["D-03", "同一姓名出现两次只替换一处，原文残留", "模型只返回一处，合并时没有补齐", "按实体值补齐全部出现位置（9da9f2c）", "两处均替换为同一编号"],
    ],
    widths=[0.6, 1.8, 1.7, 1.5, 1.1],
    size=8.5,
)
body("修复后重跑了全部 10 条端到端用例和实验 4—6 的单元测试，未发现因修改而失败的原有用例。")

heading("7.4 试用记录", 2)
body("在固定版本（9da9f2c）、固定模型（qwen2.5:1.5b）下，邀请同班同学 1 名试用核心流程。只提供运行说明，不代替操作，"
     "记录完成情况与困惑，结果见表 7-4。")
table(
    ["任务", "完成情况", "耗时", "观察与反馈"],
    [
        ["粘贴示例文本并开始检测", "独立完成", "约 20 秒", "等待时看到“检测中…”，知道程序在工作"],
        ["逐项确认 / 忽略候选", "完成，但犹豫", "约 1 分钟", "不确定“忽略”之后还能不能改回来，问了一次"],
        ["生成脱敏结果并查看预览", "完成", "约 15 秒", "先点了按钮发现是灰的，看了旁边的提示才知道要先处理完"],
    ],
    widths=[1.8, 1.3, 0.9, 2.7],
    size=9,
)
body("根据反馈做了两处调整：在“忽略”旁补了一句“导出前仍可改回确认”；把导出按钮的禁用原因从一行小字改成固定提示，"
     "并在按钮上加 title。调整后请同一位同学再走一遍，两项任务都能一次完成，没有再问“为什么点不动”。")

# ===========================================================================
heading("八、操作记录")
table(
    ["编号", "内容", "来源"],
    [
        ["图 1", "集成调用关系", "按接口与状态实现绘制"],
        ["图 2", "入口页", "集成版运行截图（http://127.0.0.1:8010）"],
        ["图 3", "检测与复核页", "同上"],
        ["图 6", "降级提示", "同上（AI_FORCE_DOWN=1 的实例）"],
        ["图 4", "导出结果", "同上"],
        ["图 5", "非法输入提示", "同上"],
        ["代码 1", "迟到结果丢弃", "web/app.py"],
    ],
    widths=[0.8, 3.0, 3.0],
)

heading("九、实验小结")
body("这次做的不是“把模型接上去”，而是把两个对不上的东西接起来：原型只有函数和候选列表，基础软件有任务、状态和人工复核；"
     "接的时候才发现，占位符标签、输出长度、同一实体的多次出现，都会在界面上变成用户看得见的问题。")
body("三处缺陷都出在边界上：脱敏引擎不认识新类型、模型输出超出上限、合并逻辑假设一个实体只出现一次。它们单看都不算复杂，"
     "但组合起来会让整条链路在真实文本上失败，只有端到端测试能暴露出来。")
body("遗留的问题主要有两个：一是任务状态只在内存里，服务重启后用户需要重新检测，这一点在页面上已明确提示；"
     "二是模型失败时只能整体降级，无法只对某一段文本重试。下一步打算把长文本切分和按段重试补上，再考虑把导出的 DOCX 格式做完整。")

out = os.path.join(REPORT_DIR, "实验8-AI能力与软件系统集成.docx")
doc.save(out)
print("saved", out)
