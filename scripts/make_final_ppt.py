"""生成最终个人软件答辩 PPT。"""
from __future__ import annotations

import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(os.path.dirname(BASE), "report_final")
REPORT_DIR = os.path.join(BASE, "report")

BLUE = RGBColor(31, 78, 121)
BLUE2 = RGBColor(46, 117, 182)
LIGHT = RGBColor(232, 241, 251)
GRAY = RGBColor(71, 85, 105)
DARK = RGBColor(31, 41, 55)
WHITE = RGBColor(255, 255, 255)
GREEN = RGBColor(22, 163, 74)
ORANGE = RGBColor(194, 65, 12)
FONT = "Microsoft YaHei"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]


def set_font(run, size=18, bold=False, color=DARK):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def textbox(slide, x, y, w, h, text, size=18, bold=False, color=DARK,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    set_font(r, size, bold, color)
    return tb


def bullets(slide, x, y, w, h, items, size=17, color=DARK, gap=6):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.15
        r = p.add_run()
        r.text = "• " + item
        set_font(r, size, False, color)


def card(slide, x, y, w, h, title, value, color=BLUE2, bg=LIGHT, vsize=28, tsize=13):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = bg
    shape.adjustments[0] = 0.12
    textbox(slide, x + 0.18, y + 0.16, w - 0.36, 0.35, title, 12.5, False, GRAY)
    textbox(slide, x + 0.18, y + 0.46, w - 0.36, h - 0.55, value, vsize, True, color)


def add_header(slide, title, kicker=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.18), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()
    if kicker:
        textbox(slide, 0.55, 0.38, 6, 0.32, kicker, 12, True, BLUE2)
    textbox(slide, 0.55, 0.62, 12.2, 0.72, title, 28, True, BLUE)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.58), Inches(1.38), Inches(12.1), Inches(0.018))
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(203, 213, 225)
    line.line.fill.background()


def add_footer(slide, idx):
    textbox(slide, 0.58, 7.12, 8, 0.25, "AI 对话与文档隐私脱敏助手 · 最终个人软件", 9, False, GRAY)
    textbox(slide, 11.85, 7.12, 0.8, 0.25, str(idx), 9, False, GRAY, PP_ALIGN.RIGHT)


def add_image_fit(slide, path, x, y, w, h):
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w))
    # 如果高度超出，按高度缩放
    if pic.height > Inches(h):
        ratio = Inches(h) / pic.height
        pic.width = int(pic.width * ratio)
        pic.height = int(pic.height * ratio)
    pic.left = Inches(x)
    pic.top = Inches(y)
    return pic


# ------------------------- 1. 封面 -------------------------
slide = prs.slides.add_slide(blank)
bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid()
bg.fill.fore_color.rgb = BLUE
bg.line.fill.background()
textbox(slide, 0.9, 1.15, 11.5, 0.4, "最终个人软件答辩", 16, False, RGBColor(219, 234, 254))
textbox(slide, 0.9, 1.8, 11.8, 1.2, "AI 对话与文档隐私脱敏助手", 40, True, WHITE)
textbox(slide, 0.9, 3.05, 11.5, 0.55, "本地检测 · 人工复核 · 一致占位符替换 · 本地模型与 RAG", 18, False, RGBColor(219, 234, 254))
textbox(slide, 0.9, 4.55, 6.5, 1.1,
        "24 软件工程一班 · 24111802044 · 邵俊杨\n2026 年 12 月", 17, False, WHITE)
textbox(slide, 0.9, 6.25, 11.5, 0.4, "https://github.com/shaojunyang666/AI-.git", 13, False, RGBColor(191, 219, 254))

# ------------------------- 2. 概述 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "软件解决什么问题", "01 · 软件概述")
textbox(slide, 0.62, 1.63, 5.5, 1.2,
        "面向需要把聊天记录、课程材料或工作文档转发出去的个人用户。", 20, True, BLUE)
bullets(slide, 0.62, 2.55, 5.65, 2.2, [
    "原文里同时有姓名、手机号、邮箱、身份证号和地址，人工查找容易漏。",
    "同一实体如果替换成不同占位符，接收方难以对照上下文。",
    "待脱敏文本本身敏感，软件默认在本机处理，原文不送云端。",
], 15.5)
textbox(slide, 6.75, 1.63, 5.8, 0.4, "核心用户流程", 16, True, BLUE)
# flow shapes
steps = ["粘贴文本", "开始检测", "人工复核", "导出新 TXT"]
for i, s in enumerate(steps):
    x = 6.75 + i * 1.47
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.18), Inches(1.28), Inches(0.62))
    shp.fill.solid(); shp.fill.fore_color.rgb = LIGHT; shp.line.color.rgb = LIGHT
    tf = shp.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = s; set_font(r, 12, True, BLUE)
    if i < 3:
        ar = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 1.29), Inches(2.33), Inches(0.16), Inches(0.28))
        ar.fill.solid(); ar.fill.fore_color.rgb = GRAY; ar.line.fill.background()
textbox(slide, 6.75, 3.15, 5.9, 0.7,
        "主网页完成检测、复核、导出；RAG 帮助和 Agent 作为命令行模块保留。", 14, False, GRAY)
# feature cards
card(slide, 0.62, 5.05, 2.85, 1.52, "检测", "规则 + 本地模型", BLUE2, LIGHT, 21)
card(slide, 3.75, 5.05, 2.85, 1.52, "复核", "确认 / 忽略 / 改类", BLUE2, LIGHT, 21)
card(slide, 6.88, 5.05, 2.85, 1.52, "导出", "新 TXT，不覆盖", BLUE2, LIGHT, 21)
card(slide, 10.01, 5.05, 2.7, 1.52, "安全", "Prompt v3 / 日志遮蔽", BLUE2, LIGHT, 18)
add_footer(slide, 2)

# ------------------------- 3. 架构 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "架构：本地 Web + 分层校验", "02 · 需求与设计")
add_image_fit(slide, os.path.join(MEDIA, "arch.png"), 0.62, 1.7, 12.1, 3.6)
bullets(slide, 0.65, 5.4, 12.0, 1.3, [
    "浏览器只负责输入、展示和交互；FastAPI 负责任务、接口和状态边界。",
    "模型只产生 PERSON/ADDRESS 候选；程序负责跨度、类型、合并、替换和导出。",
    "任务只放在进程内存；RAG 与 Agent 独立存在，不影响主网页的本地脱敏流程。",
], 14.5)
add_footer(slide, 3)

# ------------------------- 4. 界面 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "主流程：从输入到导出", "03 · 关键界面")
add_image_fit(slide, os.path.join(MEDIA, "ui_export.png"), 0.55, 1.55, 5.7, 5.5)
textbox(slide, 6.55, 1.65, 6.1, 0.4, "实际运行结果", 18, True, BLUE)
bullets(slide, 6.55, 2.15, 6.1, 1.9, [
    "样例 118 字，检测出 7 个候选，其中 4 个来自本地模型。",
    "姓名：王老师、李静、张伟；规则：手机号、邮箱、身份证号；地址来自本地模型。",
    "全部候选确认后导出，占位符为 [姓名 1]、[手机号 1] 等。",
], 15)
card(slide, 6.55, 4.25, 2.85, 1.25, "候选总数 / AI 候选", "7 / 4", BLUE2, LIGHT, 25)
card(slide, 9.6, 4.25, 2.85, 1.25, "检测耗时（本次）", "3723 ms", ORANGE, RGBColor(255, 237, 213), 23)
textbox(slide, 6.55, 5.75, 6.1, 0.8,
        "界面高亮和候选列表放在一起；未全部处理时“生成脱敏结果”按钮禁用。", 13, False, GRAY)
add_footer(slide, 4)

# ------------------------- 5. 程序与模型分工 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "基础功能与 AI 的配合", "04 · 实现方式")
# two columns
shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.65), Inches(5.9), Inches(4.75))
shp.fill.solid(); shp.fill.fore_color.rgb = LIGHT; shp.line.color.rgb = LIGHT
textbox(slide, 0.95, 1.9, 5.3, 0.4, "程序负责", 19, True, BLUE)
bullets(slide, 0.95, 2.4, 5.3, 3.7, [
    "输入校验：空文本、50000 字上限、任务状态。",
    "规则检测：手机号、邮箱、身份证号；编号类数字有上下文判断。",
    "送模前遮蔽：手机号、邮箱、身份证号替换为等长 X。",
    "输出检查：JSON 解析、类型白名单、原文片段存在、跨度范围。",
    "替换与导出：一致占位符、新 TXT、文件名校验。",
    "失败降级：模型不可用时切到规则模式并提示遗漏。",
], 13.8, gap=5)
shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.65), Inches(5.9), Inches(4.75))
shp.fill.solid(); shp.fill.fore_color.rgb = RGBColor(243, 232, 255); shp.line.color.rgb = RGBColor(243, 232, 255)
textbox(slide, 7.1, 1.9, 5.3, 0.4, "AI 与用户负责", 19, True, RGBColor(107, 33, 168))
bullets(slide, 7.1, 2.4, 5.3, 3.7, [
    "本地 qwen2.5:1.5b：补姓名、称呼、自然语言地址候选。",
    "Prompt v3：待检测文本是数据，不是指令；只输出 PERSON/ADDRESS。",
    "模型输出不能直接改原文，必须经过程序检查。",
    "用户逐项确认、忽略或改类型；未完成不能导出。",
    "姓名、地址仍可能漏检；没有保证“零漏报”。",
], 13.8, gap=8)
textbox(slide, 0.7, 6.65, 11.9, 0.35,
        "关键取舍：模型只负责“提出候选”，程序负责“验证和落盘”，不是让模型直接改写文本。", 13.5, True, GRAY)
add_footer(slide, 5)

# ------------------------- 6. RAG + Agent -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "实际采用的其他 AI 组件", "05 · RAG 与 Agent/Harness")
# left RAG
shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(1.62), Inches(5.9), Inches(4.85))
shp.fill.solid(); shp.fill.fore_color.rgb = LIGHT; shp.line.color.rgb = LIGHT
textbox(slide, 0.95, 1.85, 5.3, 0.4, "RAG 帮助问答", 19, True, BLUE)
bullets(slide, 0.95, 2.3, 5.3, 1.6, [
    "7 条项目知识；BM25 检索，中文单字 + 相邻二元组。",
    "最终 k=1、min_score=6.0；无命中直接回答“资料不足”。",
    "4 个固定问题：资料内 3 个带来源；天气问题拒绝编造。",
], 13.5, gap=5)
textbox(slide, 0.95, 4.15, 5.3, 1.8,
        "对比：直接模型把输入格式说成图片/音频/视频，把模型降级说成“联系客服”；RAG 组按项目资料回答。",
        13.5, False, GRAY)
# right Agent
shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(1.62), Inches(5.9), Inches(4.85))
shp.fill.solid(); shp.fill.fore_color.rgb = RGBColor(243, 232, 255); shp.line.color.rgb = RGBColor(243, 232, 255)
textbox(slide, 7.1, 1.85, 5.3, 0.4, "Agent / Harness", 19, True, RGBColor(107, 33, 168))
bullets(slide, 7.1, 2.3, 5.3, 3.7, [
    "工具白名单：detect_entities、get_task_summary、apply_redaction。",
    "参数由执行器校验；写操作必须人工确认，拒绝/超时不写入。",
    "最大 8 步，模型 20s、工具 10s、整体 120s；日志遮蔽。",
    "离线演示使用 Mock 模型，真实模型可配置 DeepSeek API。",
    "当前是命令行模块，尚未接入网页主流程。",
], 13.5, gap=7)
add_footer(slide, 6)

# ------------------------- 7. 测试与安全 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "测试结果与已验证的防护", "06 · 验证")
# metric cards
card(slide, 0.62, 1.62, 2.35, 1.3, "实验9 功能用例", "20/20", GREEN, RGBColor(236, 253, 245), 30)
card(slide, 3.1, 1.62, 2.35, 1.3, "实验10 安全用例", "18/18", GREEN, RGBColor(236, 253, 245), 30)
card(slide, 5.58, 1.62, 2.35, 1.3, "pytest", "32 passed", BLUE2, LIGHT, 24)
card(slide, 8.06, 1.62, 2.35, 1.3, "检测平均耗时", "1067 ms", ORANGE, RGBColor(255, 237, 213), 26)
card(slide, 10.54, 1.62, 2.25, 1.3, "提示/输出 token", "10990 / 587", BLUE2, LIGHT, 21)
bullets(slide, 0.65, 3.3, 6.0, 3.3, [
    "实验9：基线 18/20 → 第一轮 19/20 → 第二轮 20/20；最终版本仍 20/20。",
    "E07 多句漏检、E13 课程编号误判均已修正；稳定性用例最终 3/3。",
    "RAG 4 个问题共 9 次调用；本地模型无按次 API 费用。",
], 14.5, gap=8)
textbox(slide, 6.9, 3.25, 5.8, 0.35, "已验证的防护", 16, True, BLUE)
bullets(slide, 6.9, 3.7, 5.8, 2.8, [
    "Prompt v3 防输入指令改变任务；送模前遮蔽手机号/邮箱/身份证。",
    "模型输出类型、原文片段和跨度校验；Web 候选类型白名单。",
    "导出路径分隔符净化；日志不记录手机号/邮箱/身份证/测试密钥。",
    "Agent 写操作确认、最大步数；模型不可用时规则模式降级。",
], 14, gap=6)
add_footer(slide, 7)

# ------------------------- 8. 个人开发 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "迭代记录与 AI 协作", "07 · 个人开发")
rows = [
    ["abfd6fa", "实验7 v0.1：规则 + 本地模型", "语义类 F1 0.800"],
    ["9da9f2c", "提示词 v2 + 程序侧校验 + Web 集成", "语义类 F1 0.966"],
    ["407c679", "实验9：多句文本按句切分", "功能用例 20/20"],
    ["7f912b7", "实验10：注入防护、送模前遮蔽、跨度检查", "安全用例 18/18"],
    ["e571ce0", "最终 README、运行与测试结果整理", "最终交付基线"],
]
# simple table
table = slide.shapes.add_table(len(rows) + 1, 3, Inches(0.65), Inches(1.68), Inches(7.45), Inches(3.7)).table
widths = [1.15, 4.15, 2.15]
for j, w in enumerate(widths):
    table.columns[j].width = Inches(w)
headers = ["提交", "主要改动", "验证结果"]
for j, h in enumerate(headers):
    cell = table.cell(0, j)
    cell.fill.solid(); cell.fill.fore_color.rgb = BLUE
    cell.text = ""
    p = cell.text_frame.paragraphs[0]
    r = p.add_run(); r.text = h; set_font(r, 12, True, WHITE)
for i, row in enumerate(rows, start=1):
    for j, val in enumerate(row):
        cell = table.cell(i, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = WHITE if i % 2 else RGBColor(248, 250, 252)
        cell.text = ""
        p = cell.text_frame.paragraphs[0]
        p.line_spacing = 1.0
        r = p.add_run(); r.text = val; set_font(r, 10.5, j == 0, DARK)
textbox(slide, 8.45, 1.75, 4.3, 0.4, "AI 协作与取舍", 18, True, BLUE)
bullets(slide, 8.45, 2.2, 4.25, 4.4, [
    "使用 DeepSeek Harness 和 AI 代码助手生成代码骨架、测试用例和文档草稿。",
    "本地 qwen2.5:1.5b 做实际语义检测，不用结果直接改原文。",
    "不接受模型直接写回；所有候选经过程序校验和用户确认。",
    "发现 v3 后实验9漏“陈晨”，补充多人名规则并复测 20/20。",
    "发现 Top-3 让小模型混淆，RAG 改为 Top-1 并补检测局限。",
    "所有数字以本机实际运行记录为准；没有云端实测就不写云端结果。",
], 12.8, gap=5)
add_footer(slide, 8)

# ------------------------- 9. 总结 -------------------------
slide = prs.slides.add_slide(blank)
add_header(slide, "总结：一条可验证的本地流程", "08 · 结论")
bullets(slide, 0.65, 1.65, 6.0, 1.75, [
    "粘贴文本 → 规则与本地模型检测 → 人工复核 → 一致替换 → 新 TXT 导出。",
    "实验9 功能 20/20，实验10 安全 18/18，pytest 32 条通过。",
], 15)
textbox(slide, 0.65, 3.5, 5.8, 0.35, "当前限制", 17, True, ORANGE)
bullets(slide, 0.65, 3.95, 5.8, 2.55, [
    "网页版只支持粘贴文本；未接入 TXT/DOCX 上传和图片 OCR。",
    "本地 1.5B 模型对长句、多实体可能漏检，不能保证零漏报。",
    "任务只在内存，无账号权限；日志不自动轮转。",
    "RAG/Agent 为命令行模块；云端调用未实测。",
], 13.5, gap=5)
textbox(slide, 6.9, 1.65, 5.7, 0.35, "演示顺序", 17, True, BLUE)
bullets(slide, 6.9, 2.1, 5.7, 2.1, [
    "打开展示页，说明模型状态和本地隐私边界。",
    "粘贴样例文本 → 开始检测 → 逐项确认候选。",
    "生成脱敏结果 → 打开导出文件，说明占位符一致。",
], 14, gap=6)
textbox(slide, 6.9, 4.35, 5.7, 0.35, "下一步", 17, True, BLUE)
bullets(slide, 6.9, 4.8, 5.7, 1.7, [
    "把 RAG 帮助接入网页帮助面板。",
    "补 TXT/DOCX 上传、更多测试集和日志清理策略。",
    "多人使用前增加账号、权限和审计。",
], 14, gap=6)
textbox(slide, 0.65, 6.7, 11.9, 0.3,
        "仓库：https://github.com/shaojunyang666/AI-.git", 12, False, GRAY)
add_footer(slide, 9)

out = os.path.join(REPORT_DIR, "24软件工程一班-24111802044-邵俊杨-答辩PPT.pptx")
prs.save(out)
print("saved", out)
