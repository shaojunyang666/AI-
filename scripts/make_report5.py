"""生成实验5实验报告 DOCX（精简版，基于实际本地 RAG 运行）。"""
from __future__ import annotations

import json
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.rag.rag import KNOWLEDGE

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts", "exp5")
MEDIA = os.path.join(os.path.dirname(BASE), "report_media5")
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
    _set_font(r, east=EAST_HEAD, size={1: 15, 2: 12.5}[level], bold=True)


def body(text, bold=False, size=11):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    _set_font(r, size=size, bold=bold)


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


with open(os.path.join(ART, "rag_results.json"), encoding="utf-8") as f:
    rag = json.load(f)

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("实验 5：LLM、Context 与 RAG 实现")
_set_font(r, east=EAST_HEAD, size=18, bold=True)
sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手 · 本地帮助问答 RAG 实现")
_set_font(r, east=EAST_HEAD, size=11.5)

heading("一、基本信息")
table(
    ["项目", "内容"],
    [
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["学生姓名", "邵俊杨"],
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["实验名称", "LLM、Context 与 RAG 实现"],
        ["文档版本", "V1.0"],
        ["前置文档", "实验 2 需求、实验 3 架构、实验 4 基础功能"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git（已推送 main）"],
        ["相关提交", "d74c931（实验1—5报告入库）、7f912b7（安全加固）、b739883（实验10报告）"],
        ["实验日期", "2026 年 12 月 15 日"],
    ],
    widths=[1.5, 5.0],
)

heading("二、实验目的")
for s in [
    "1. 编写并运行模型调用代码，掌握输入组织、结构化输出校验和调用失败处理。",
    "2. 完成资料切分、检索、上下文组织、回答生成与来源引用，理解 RAG 各环节的作用。",
    "3. 使用固定问题集对比直接调用模型与使用 RAG 的回答，分析效果与局限。",
]:
    body(s)

# ===========================================================================
heading("三、LLM 调用与输出格式（2.1）")

heading("3.1 任务说明与用户故事", 2)
body("本实验的问答任务用于个人软件的使用帮助：用户询问软件支持哪些输入、如何复核候选项、模型不可用时如何处理，"
     "系统根据项目知识库回答并给出来源编号。对应实验 2 的用户故事是：作为第一次使用隐私脱敏助手的用户，"
     "我希望通过自然语言询问软件功能、操作方法和隐私边界，以便正确使用检测、复核和脱敏功能。")
body("该任务的输出用于帮助面板或命令行入口，不直接处理待脱敏原文；待脱敏文本仍由本地规则和语义检测流程处理。")

heading("3.2 模型配置与调用方式", 2)
body("当前实验环境没有提供可用的云端 API 密钥，因此实际运行使用本机 Ollama 的 qwen2.5:1.5b 模型，"
     "通过 OpenAI 兼容的 /v1/chat/completions 接口调用。代码中的 base_url、api_key 和 model 可以替换为云端服务，"
     "但本报告不把本地调用写成云端调用；如果需要云端结果，应配置 .env 中的真实密钥后重新运行。")
table(
    ["项目", "配置"],
    [
        ["模型", "qwen2.5:1.5b（本地 Ollama）"],
        ["接口", "http://127.0.0.1:11434/v1，OpenAI 兼容 Chat Completions"],
        ["参数", "temperature=0，max_tokens=300，timeout=20s"],
        ["密钥", "本地占位值 ollama；真实云端密钥不写进代码，.env 已加入 .gitignore"],
        ["调用入口", "python -m app.rag.rag；连接失败测试 python -m app.rag.error_test"],
    ],
    widths=[1.3, 5.2],
    size=9,
)
code_block("""client = OpenAI(api_key=\"ollama\", base_url=\"http://127.0.0.1:11434/v1\", timeout=20)
resp = client.chat.completions.create(
    model=\"qwen2.5:1.5b\",
    messages=[{\"role\": \"system\", \"content\": system},
              {\"role\": \"user\", \"content\": \"资料：\\n\" + context + \"\\n问题：\" + query}],
    temperature=0, max_tokens=300,
)""")

heading("3.3 输入与失败测试", 2)
body("正常测试使用软件帮助问题，例如“软件支持哪些输入格式？”；超范围测试使用“黄山市今天的天气怎么样？”；"
     "缺少必要信息的情况通过没有检索结果的查询验证。连接失败测试把 base_url 改为未监听的 11435 端口，"
     "程序捕获异常并返回明确的错误字符串，而不是继续把失败结果当作回答。")
code_block("""PS project> python -m app.rag.error_test
模型调用失败：APIConnectionError：Connection error.""")

# ===========================================================================
heading("四、Prompt 与上下文组织（2.2）")

heading("4.1 Prompt V1 与 V2", 2)
body("V1 只要求“根据资料回答问题”，模型可能省略来源；V2 增加“不得使用资料之外的知识、回答简洁、资料不能回答时只写资料不足”的要求。"
     "实际调用中，V2 的答案后由程序追加检索到的来源编号，若没有检索命中则不会追问模型。")
table(
    ["版本", "系统提示词", "说明"],
    [["V1", "你是一个软件帮助问答助手，请根据资料回答问题。", "初始版本；来源标注由模型自行决定"],
     ["V2", "只根据给定资料回答软件帮助问题，不得使用资料之外的知识；回答简洁；资料不能回答时只写“资料不足，无法回答”。", "当前版本；程序在答案末尾附加 [S编号]"]],
    widths=[0.55, 3.8, 2.25],
    size=8.8,
)
pc = rag["prompt_compare"]
table(
    ["版本", "问题", "实际回答"],
    [["V1", pc["question"], pc["v1"]], ["V2", pc["question"], pc["v2"]]],
    widths=[0.55, 2.1, 3.9],
    size=8.8,
)

heading("4.2 RAG 用户消息模板与完整输入", 2)
body("每次只把当前问题和一个 Top-1 资料片段提供给模型，不加入历史对话、账号或用户资料。下面是一次实际输入的结构：")
code_block("""资料：
[S1] 支持的输入格式：软件支持粘贴中文文本，以及导入UTF-8编码的TXT和DOCX文件。当前版本不支持图片、扫描PDF和音视频。

问题：软件支持哪些输入格式？""")
body("检索片段、问题和来源编号都保存在 artifacts/exp5/rag_results.json，按问题可以复查。V2 的回答中来源编号由程序根据实际命中的片段附加，"
     "不是让模型自行编造编号。")

heading("4.3 上下文精简", 2)
body("本实验没有把实验 2—8 的整份文档全部放入上下文，而是整理成 7 条短知识，每条只保留与使用帮助相关的内容。"
     "实验 9 的数据还说明，小模型面对过多片段容易混淆：最初尝试 Top-3 时，“软件是否保证检测出所有个人信息”被回答为资料不足；"
     "改为 Top-1、阈值 6.0 后，4 个固定问题都能按预期回答。这是根据实际测试得到的调整，不是一次性设计。")

# ===========================================================================
heading("五、知识库与切分策略（2.3）")

heading("5.1 知识库清单", 2)
body("知识库由实验 2、3、4、8 的项目文档整理而来，共 7 条，保存在 app/rag/rag.py 的 KNOWLEDGE 列表中；"
     "内容都是软件说明和虚构示例，没有真实用户数据、密钥或个人信息。")
table(
    ["编号", "标题", "内容摘要", "来源"],
    [
        ["S1", "支持的输入格式", "粘贴文本、UTF-8 TXT、DOCX；不支持图片和扫描 PDF", "实验2/4/8文档"],
        ["S2", "检测类型", "规则检测手机号/邮箱/身份证；模型补充姓名/地址", "实验2—7文档"],
        ["S3", "人工复核与导出", "逐项确认/忽略，导出新 TXT，不覆盖原文件", "实验4/8文档"],
        ["S4", "隐私边界", "原文本机处理，日志不记原文，模型在本地", "实验5/8/10文档"],
        ["S5", "模型失败降级", "切到规则模式，姓名地址可能遗漏，提示人工检查", "实验4/7/9文档"],
        ["S6", "任务状态与限制", "空文本/超长拒绝；未复核不能导出；重启丢失", "实验4/8文档"],
        ["S7", "检测局限", "辅助工具，不能保证零漏报，导出前人工复核", "实验2/8文档"],
    ],
    widths=[0.5, 1.2, 3.1, 1.2],
    size=8.5,
)
body("切分策略是“一条知识一个片段”：每条由标题加正文组成，不再二次切分，因此相邻片段不重叠；"
     "片段大小约为 30—80 个中文字符，适合单条问题。更新时在 KNOWLEDGE 列表追加一条，重新运行即可建立索引。")

heading("5.2 片段抽查", 2)
for sid in ("S1", "S5", "S7"):
    d = next(x for x in KNOWLEDGE if x["id"] == sid)
    body(f"{sid}（{d['title']}）：{d['content']}", size=10)

# ===========================================================================
heading("六、检索与 RAG 最小链路（2.4）")

heading("6.1 检索方法与参数", 2)
body("检索使用本地 BM25 实现。分词规则是英文/数字按单词切分，中文同时保留单字和相邻字二元组，标题和正文一起计分。"
     "本实验取 k=1、min_score=6.0：4 个固定问题中，前三个命中单条资料，超范围的天气问题没有命中；"
     "没有命中时直接返回“资料不足，无法回答”，不把模型的一般知识当作资料。")
table(
    ["问题", "命中片段", "BM25 分数", "处理结果"],
    [
        [r["question"], "、".join(h["id"] for h in r["hits"]) or "无", "、".join(str(h["score"]) for h in r["hits"]) or "-",
         "进入模型" if r["hits"] else "资料不足"]
        for r in rag["records"]
    ],
    widths=[2.0, 1.3, 0.9, 1.4],
    size=8.8,
)

heading("6.2 最小 RAG 链路", 2)
body("问题输入 → 分词与 BM25 检索 → 阈值判断 → 组织上下文和来源编号 → 调用本地模型 → 程序校验答案并附加来源编号 → 输出。"
     "检索和生成代码集中在 app/rag/rag.py，入口是 python -m app.rag.rag；连接地址和模型在函数参数中可替换，"
     "但本实验实际运行的是本地 Ollama。")
body("一次完整回答示例（问题：模型不可用时系统会怎样处理）：")
code_block("""资料：
[S5] 模型失败降级：本地模型不可用时，系统切换到规则模式，仍能检测手机号、邮箱和身份证号，
但姓名和地址可能遗漏，需要人工检查。

问题：模型不可用时系统会怎样处理？
回答：系统会切换到规则模式，但仍能检测手机号、邮箱和身份证号，但姓名和地址可能遗漏，
需要人工检查。 依据：[S5]""")

# ===========================================================================
heading("七、对比测试与质量分析（2.5）")

heading("7.1 固定问题与对比结果", 2)
body("固定问题共 4 个，覆盖单片段可回答、软件边界问题和超范围问题。直接模型组只给问题；RAG 组加入 Top-1 资料和来源编号。"
     "两边使用同一本地模型 qwen2.5:1.5b、相同温度和输出上限。")
rows = []
for r in rag["records"]:
    rows.append([r["question"], r["rag"], r["direct"]])
table(["问题", "RAG 组回答", "直接模型组回答"], rows,
      widths=[1.35, 2.55, 2.55], size=8.3)
body("对比结论：直接模型组在输入格式和模型降级问题上加入了软件没有的能力或处理方式；在天气问题上直接给出天气结果，没有说明资料限制。"
     "RAG 组在三个资料可回答的问题上给出资料支持的回答，并在来源可回答的问题后附 [S1]、[S5]、[S7]；天气问题返回资料不足。"
     "这说明在有限知识库上，RAG 能减少无依据回答，但回答是否完整仍取决于知识条目和检索。")

heading("7.2 耗时与调用次数", 2)
avg_rag = sum(r["rag_ms"] for r in rag["records"]) / len(rag["records"])
avg_direct = sum(r["direct_ms"] for r in rag["records"]) / len(rag["records"])
table(
    ["问题", "RAG 耗时(ms)", "直接模型耗时(ms)"],
    [[r["question"], r["rag_ms"], r["direct_ms"]] for r in rag["records"]],
    widths=[2.6, 1.5, 1.5],
    size=8.8,
)
body(f"每个问题分别调用 RAG 组和直接模型组一次，4 个问题共 8 次调用，另加 Prompt V1 对比 1 次，共 9 次本地模型调用。"
     f"RAG 组平均 {avg_rag:.1f} ms，直接模型组平均 {avg_direct:.1f} ms；本机模型没有按次 API 费用，token 数未单独统计，"
     "调用次数和耗时已记录在 artifacts/exp5/rag_results.json。")

heading("7.3 当前局限", 2)
body("知识库只有 7 条，不能覆盖所有使用问题；BM25 对同义词和复杂语义的召回有限；Top-1 虽然减少了小模型混淆，"
     "但可能漏掉需要多条资料综合的问题；阈值 6.0 由这 4 个样例调出，不能直接推广到更大的知识库。"
     "本实验没有配置云端密钥，因此云端模型的实际调用、费用和限流测试尚未完成，报告中已明确使用本地 Ollama。")

# ===========================================================================
heading("八、模块调用与后续使用（2.6）")

heading("8.1 可调用模块和入口", 2)
body("检索与生成已封装在 app/rag/rag.py：BM25.retrieve(query, k=1, min_score=6.0) 返回命中片段，"
     "ask_model(query, hits, version='v2') 调用本地模型并在需要时附加来源编号；命令行入口为 python -m app.rag.rag。"
     "连接失败测试入口为 python -m app.rag.error_test。")
code_block("""python -m app.rag.rag          # 运行 4 个固定问题和对比
python -m app.rag.error_test   # 连接失败测试""")

heading("8.2 后续接入与改进", 2)
body("后续把这个模块接到实验 8 的“使用帮助”面板：输入问题后显示回答、Top-1 片段和来源编号；模型或检索失败时显示资料不足，"
     "不影响任务创建、规则检测、人工复核和脱敏预览。改进方向是增加知识条目、对长问题使用 Top-2 并进行答案裁剪、"
     "记录真实 token 数，以及配置云端密钥后重新测试云端调用。")

# ===========================================================================
heading("九、操作记录")
body("本次 RAG 实验的运行记录如下。图 1 是 4 个固定问题、Prompt V1/V2 对比和连接失败测试的命令行输出；"
     "实际回答和检索结果保存在 artifacts/exp5/rag_results.json。")
table(
    ["编号", "内容", "来源"],
    [
        ["图 1", "RAG 问答、Prompt 对比、连接失败测试", "report_media5/fig5_terminal.png"],
        ["代码 1", "BM25 检索与模型调用", "app/rag/rag.py"],
        ["日志 1", "4 个问题及 V1/V2 输出", "artifacts/exp5/rag_results.json、rag_run.txt"],
        ["日志 2", "连接失败测试", "artifacts/exp5/rag_error.txt"],
    ],
    widths=[0.7, 2.9, 2.8],
    size=9,
)
picture(os.path.join(MEDIA, "fig5_terminal.png"), 6.2, "图 1 RAG 问答、Prompt 对比与连接失败测试")

heading("十、实验小结")
body("本实验做了一个本地帮助问答的最小 RAG：把项目文档整理成 7 条知识，用 BM25 检索出 Top-1 片段，"
     "把片段和问题组织成 Prompt，调用本地 qwen2.5:1.5b 生成回答，并由程序附加来源编号。"
     "4 个固定问题的对比显示，直接模型组会补充软件没有的格式、处理方式或天气信息，RAG 组能依据知识库回答，"
     "在没有检索结果时说明资料不足。")
body("调试中发现的实际情况是：小模型在 Top-3 片段上容易混淆，其中“是否保证检测出所有个人信息”的问题被误答为资料不足；"
     "把检索改为 Top-1、阈值 6.0 并补充检测局限知识后重新运行，四个问题都符合预期。"
     "这说明 RAG 的效果不仅取决于模型，也取决于检索片段的数量、阈值和知识条目质量。")
body("目前知识库小、检索方式简单，平均 RAG 耗时约 329 ms，且没有配置云端密钥，未做真实云端调用；"
     "后续需要扩充知识、增加语义检索和 token 统计，再把模块接到软件的使用帮助面板。")

out = os.path.join(REPORT_DIR, "实验5-LLM、Context与RAG实现.docx")
doc.save(out)
print("saved", out)
