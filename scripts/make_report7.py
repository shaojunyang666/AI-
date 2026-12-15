"""生成实验7实验报告 DOCX。"""
from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts")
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
    sizes = {1: 15, 2: 12.5}
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    _set_font(r, east=EAST_HEAD, ascii_=ASCII_BODY, size=sizes[level], bold=True)
    return p


def body(text, bold=False, size=11):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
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
    return p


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


def load_json(name):
    with open(os.path.join(ART, name), encoding="utf-8") as f:
        return json.load(f)


# ===========================================================================
ev1 = load_json("eval_v1.json")
ev2 = load_json("eval_v2.json")
ev0 = load_json("eval_baseline.json")

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("实验 7：个人软件核心 AI 能力原型设计与开发")
_set_font(r, east=EAST_HEAD, size=18, bold=True)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手 · 本地语义实体识别原型")
_set_font(r, east=EAST_HEAD, size=11.5)

heading("一、基本信息")
table(
    ["项目", "内容"],
    [
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["学生姓名", "邵俊杨"],
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["实验名称", "个人软件核心 AI 能力原型设计与开发"],
        ["文档版本", "V1.0"],
        ["前置文档", "实验 2 需求、实验 3 架构、实验 4 基础功能、实验 5 LLM/RAG、实验 6 Agent"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git（已推送；原型提交 abfd6fa、9da9f2c，报告提交 d74c931）"],
        ["实验日期", "2026 年 11 月 30 日"],
    ],
    widths=[1.5, 5.2],
)

heading("二、实验目的")
for s in [
    "1. 围绕个人软件的核心价值，根据实际需要选择 LLM、RAG、工具调用或 Agent/Harness，形成端到端 AI 原型。",
    "2. 用输入输出要求、代表性样例和适合本项目的指标判断原型是否真正解决用户问题。",
    "3. 通过两周迭代形成可演示、可测试、可继续集成的核心 AI 能力。",
]:
    body(s)

# ===========================================================================
heading("三、核心价值与 AI 用例（2.1）")

heading("3.1 调用时刻与可观察价值", 2)
body("本原型用于任务流程的第二步：用户粘贴聊天记录、课程材料或工作文档并点击“开始检测”时调用。"
     "实验 4 的基础版本只能标出手机号、邮箱和身份证号，姓名和地址需要用户自行框选；"
     "原型将这两类依赖上下文的信息也转为候选项，由用户逐项确认。")
body("以同一条样例说明可观察的变化：基础版本在“请把这份材料转给王老师……李静住在安徽省芜湖市镜湖区北京路 12 号”这段文字上只报出手机号和邮箱；"
     "原型在此基础上多出“王老师”“李静”和完整地址三个候选，确认后分别替换为 [姓名 1]、[姓名 2] 和 [地址 1]。")

heading("3.2 价值假设与成功标准", 2)
body("原型以“减少用户查找时间”为指标，不追求最高准确率。成功标准在评测前确定，评测时使用同一套判定规则。")
table(
    ["维度", "价值假设", "判定方式"],
    [
        ["任务可完成", "候选被确认后能生成一致的脱敏副本", "导出文本中不再出现已确认的原值，占位符编号唯一"],
        ["结果有效", "姓名、地址能被稳定识别，误报可以被忽略", "语义类精确率、召回率均不低于 0.80"],
        ["用户成本", "用户不再需要逐字寻找姓名和地址", "同一条样例中，人工需要补充的实体数量下降"],
        ["响应可接受", "本地模型在个人电脑上能用", "单条 500 字以内文本，检测耗时不超过 3 秒"],
        ["可降级", "模型不可用时流程不中断", "关闭模型后仍能以规则模式完成检测和导出"],
    ],
    widths=[1.1, 3.0, 2.6],
)

heading("3.3 本次只做一项能力", 2)
body("原型只实现“语义候选识别”，其余相关能力暂不实现，原因见下表。两周时间用于可评测的核心链路，"
     "避免功能铺开但每项只完成一部分。")
table(
    ["暂不实现", "原因"],
    [
        ["图片、扫描 PDF 的 OCR", "需要额外模型和版面分析，与本次验证的“语义识别是否有效”不是同一个问题"],
        ["自定义词典与规则编辑器", "属于实验 2 中优先级 P2 的功能，等核心链路稳定后再做"],
        ["云端大模型", "与实验 3 确定的“原文默认本地处理”冲突，且原型阶段没有必要"],
        ["模型微调", "标注数据不足，先验证通用小模型加提示词能否达到可用水平"],
    ],
    widths=[1.8, 4.9],
)

# ===========================================================================
heading("四、输入输出要求与评测集（2.2）")

heading("4.1 输入与输出约定", 2)
body("原型接收实验 4 解析模块产生的纯文本，输出候选列表。字段约定见下表。")
table(
    ["项目", "约定", "由谁检查"],
    [
        ["输入", "UTF-8 中文文本，单次不超过 50000 字；不接收文件", "接口层校验长度与空值"],
        ["模型输入", "固定提示词 + 原文，原文不截断、不做改写", "程序记录摘要"],
        ["模型输出", "JSON：entities[{type, text, confidence}]，type 只允许 PERSON / ADDRESS", "程序解析与校验"],
        ["候选字段", "type、start、end、confidence、source", "程序定位偏移"],
        ["失败反馈", "status 为 unavailable / timeout / invalid_output，并给出 detail", "流水线转降级并提示"],
        ["人工判断", "地址是否真的能定位到人、姓名是否指真人", "用户复核"],
    ],
    widths=[1.2, 3.6, 1.9],
)

heading("4.2 评测集", 2)
body("评测集共 12 条，覆盖正常输入、重复实体、信息不足、混淆负例和超出能力范围五类。样例全部为虚构内容，"
     "统一编号后存成独立文件 app/ai/eval/entities_eval.json，不同版本用同一批输入重复测试。")
samples = json.load(open(os.path.join(BASE, "app", "ai", "eval", "entities_eval.json"), encoding="utf-8"))["samples"]
rows = []
for s in samples:
    gold = "、".join(f"{g['type']}「{g['text']}」" for g in s["gold"]) or "无"
    rows.append([s["id"], s["category"], s["text"][:28] + ("…" if len(s["text"]) > 28 else ""), gold[:42]])
table(["编号", "类别", "输入摘要", "期望结果"], rows, widths=[0.6, 0.9, 2.9, 2.3], size=8.5)

heading("4.3 判定规则", 2)
bullet("按字符跨度严格匹配：类型相同、起止位置完全一致才算命中；只比较“有没有找到这个词”不算。")
bullet("同一实体多次出现时按出现次数计，重复的“张伟”要报两次，否则无法验证一致替换。")
bullet("格式类（手机号、邮箱、身份证号）和语义类（姓名、地址）分开统计，避免格式规则的分数掩盖语义能力的不足。")
bullet("基线为规则检测器，即实验 4 的基础版本；原型与基线使用同一批输入和同一套判定规则。")

# ===========================================================================
heading("五、原型架构与技术组合（2.3）")

heading("5.1 原型数据流", 2)
body("原型是一条顺序流水线：规则和模型并行产出候选，程序负责校验、合并，最后交给人工复核。数据流见图 1。")
picture(os.path.join(MEDIA, "fig7_dataflow.png"), 6.2, "图 1 核心 AI 能力原型数据流")

heading("5.2 技术组合与选择理由", 2)
table(
    ["组成", "选择", "理由"],
    [
        ["语义识别", "本地 qwen2.5:1.5b（Ollama，OpenAI 兼容接口）", "原文不出本机；CPU 可运行；无按次费用；接口协议与云端兼容，便于以后替换"],
        ["格式识别", "实验 4 的规则检测器", "手机号、邮箱、身份证号有确定规则，用模型反而更贵、更不稳定"],
        ["结果校验", "程序侧规则（跨度定位、类型白名单、地址特征）", "模型只给片段不给偏移，必须由程序定位并过滤明显错误"],
        ["输出格式", "JSON + 一次括号补齐修复", "小参数模型容易写超长度，先修复再判断是否降级"],
    ],
    widths=[1.0, 2.6, 3.1],
)

heading("5.3 配置集中管理", 2)
body("模型名称、接口地址、温度、最大输出长度和提示词版本都放在 app/ai/config.json 中，提示词单独存成文本文件，"
     "换模型或改提示词不需要动代码。密钥不写入仓库：本地 Ollama 使用固定的占位密钥，云端调用时才读环境变量。")
code_block("""{
  "provider": "ollama-openai-compatible",
  "base_url": "http://127.0.0.1:11434/v1",
  "model": "qwen2.5:1.5b",
  "temperature": 0.0,
  "max_tokens": 512,
  "timeout_seconds": 60,
  "prompt_version": "v2"
}""")
body("提示词按版本存放：app/ai/prompts/semantic_v1.txt（初版）与 semantic_v2.txt（修订版）。评测脚本用 --version 切换版本，"
     "保证两次评测只改变提示词，其余条件不变。")

# ===========================================================================
heading("六、端到端主链路实现（2.4）")

heading("6.1 代码结构", 2)
table(
    ["文件", "职责"],
    [
        ["app/ai/semantic_detector.py", "调用本地模型；解析 JSON；把片段定位成字符跨度；处理超时与非法输出"],
        ["app/ai/pipeline.py", "规则 + 语义结果合并；类型白名单、地址特征检查、重复实体补齐"],
        ["app/ai/prompts/semantic_v1.txt / v2.txt", "两版提示词"],
        ["app/ai/eval/entities_eval.json", "12 条评测样例与期望结果"],
        ["app/ai/evaluate.py", "评测入口，输出 artifacts/eval_*.json"],
        ["app/ai/cli.py", "单条文本的命令行入口，用于人工检查"],
    ],
    widths=[2.7, 4.0],
)

heading("6.2 关键实现", 2)
body("模型调用本身只有十几行，真正决定可用性的是调用之后的三步：解析、定位、校验。下面这段是解析与定位的核心逻辑。")
code_block("""def _parse_and_validate(self, raw, text):
    data, repaired = self._loads_with_repair(raw)   # 容忍代码块包裹与末尾截断
    if data is None:
        return [], "返回内容不是合法 JSON"
    items = data.get("entities") if isinstance(data, dict) else data
    for item in items:
        etype, value = item.get("type", "").upper(), item.get("text")
        if etype not in ("PERSON", "ADDRESS") or not value:
            continue
        start = text.find(value)          # 片段必须能在原文中找到
        if start < 0:
            continue
        ...
        found.append(SemanticEntity(etype, start, start + len(value), conf))""")
body("合并阶段的取舍是“规则优先、模型补充”：与规则结果重叠的模型候选直接丢弃；语义候选先过类型白名单和地址特征检查，"
     "再对同名实体补齐全部出现位置，保证替换时编号一致。")
code_block("""def _accept(entity_type, text):
    if entity_type == "PERSON":
        return len(text) >= 2 and text not in PERSON_STOPWORDS
    if entity_type == "ADDRESS":
        return len(text) >= 5 and ADDRESS_CUE.search(text)   # 号/室/楼/栋/路/街…
    return True""")

heading("6.3 失败处理", 2)
table(
    ["情况", "程序行为", "用户看到什么"],
    [
        ["Ollama 未启动 / 连接失败", "返回 status=unavailable，流水线降级为规则模式", "黄色提示“语义模型不可用，姓名和地址可能遗漏”"],
        ["调用超过 60 秒", "status=timeout，同样降级", "同上，并记录超时"],
        ["输出不是 JSON 或字段缺失", "先尝试截断修复，仍失败则 status=invalid_output", "降级提示，日志保留原始输出片段"],
        ["片段在原文中找不到", "丢弃该候选", "无提示，计入“未通过校验”"],
        ["类型不在白名单（如模型返回 PHONE）", "丢弃", "无提示"],
    ],
    widths=[1.7, 3.0, 2.5],
)

heading("6.4 运行记录", 2)
body("图 2 是评测脚本和单条样例的实际运行输出。上行是 12 条样例的评测汇总，下行是命令行入口对一条样例的检测结果："
     "“王老师”和地址来自本地模型（source=local_llm），手机号来自规则（source=rule）。")
picture(os.path.join(MEDIA, "fig7_run.png"), 6.2, "图 2 原型评测与单条样例运行输出（真实日志）")

# ===========================================================================
heading("七、原型评测与基线比较（2.5）")

heading("7.1 基线", 2)
body("基线选择实验 4 的规则检测器，因为它已经在软件里跑通，用户能直接对比“加不加 AI 差在哪里”。"
     "两者使用同一批 12 条样例、同一套跨度判定规则，只有检测器不同。")

heading("7.2 评测结果", 2)
body("三个版本的结果见下表。v0.1 为初版（提示词 v1，只做重叠去重），v0.2 为修订版（提示词 v2 加程序侧校验）。")


def row_of(ev, t):
    v = ev["per_type"][t]
    return [t, v["tp"], v["fp"], v["fn"], f"{v['precision']:.3f}", f"{v['recall']:.3f}", f"{v['f1']:.3f}"]


rows = []
for t in ["PHONE", "EMAIL", "ID_CARD"]:
    rows.append(row_of(ev0, t) + ["基线"])
rows.append(["格式类 micro", "", "", "", f"{ev0['format_micro']['precision']:.3f}",
             f"{ev0['format_micro']['recall']:.3f}", f"{ev0['format_micro']['f1']:.3f}", "基线"])
for t in ["PERSON", "ADDRESS"]:
    rows.append(row_of(ev1, t) + ["v0.1"])
rows.append(["语义类 micro", "", "", "", f"{ev1['semantic_micro']['precision']:.3f}",
             f"{ev1['semantic_micro']['recall']:.3f}", f"{ev1['semantic_micro']['f1']:.3f}", "v0.1"])
for t in ["PERSON", "ADDRESS"]:
    rows.append(row_of(ev2, t) + ["v0.2"])
rows.append(["语义类 micro", "", "", "", f"{ev2['semantic_micro']['precision']:.3f}",
             f"{ev2['semantic_micro']['recall']:.3f}", f"{ev2['semantic_micro']['f1']:.3f}", "v0.2"])
table(["类型", "TP", "FP", "FN", "精确率", "召回率", "F1", "版本"], rows,
      widths=[1.3, 0.55, 0.55, 0.55, 0.8, 0.8, 0.8, 0.8], size=9)

body("下表列出耗时与用量。本地模型没有接口费用，仅记录实际耗时和 token 数，便于后续换模型时对比。")
table(
    ["版本", "样本数", "模型调用", "平均耗时(ms)", "输入 token", "输出 token"],
    [
        ["基线（规则）", ev0["sample_count"], 0, f"{ev0['avg_latency_ms']:.1f}", "-", "-"],
        ["v0.1", ev1["sample_count"], ev1["model_calls"], f"{ev1['avg_latency_ms']:.1f}",
         ev1.get("prompt_tokens"), ev1.get("completion_tokens")],
        ["v0.2", ev2["sample_count"], ev2["model_calls"], f"{ev2['avg_latency_ms']:.1f}",
         ev2.get("prompt_tokens"), ev2.get("completion_tokens")],
    ],
    widths=[1.3, 0.8, 0.9, 1.2, 1.0, 1.0],
)

heading("7.3 错误分析", 2)
body("下表列出两版的主要错误，用于确定第二周的修改内容。")
table(
    ["样例", "现象", "原因", "处理"],
    [
        ["S02 重复实体", "v0.1 只报出第一处“张伟”，第二处漏检", "模型只返回一次同名实体，程序没有补齐", "合并阶段对同一实体补齐全部出现位置"],
        ["S03 信息不足", "v0.1 把“原来的地方”当成地址", "模型对“地址”的理解过宽", "程序要求地址包含数字或号/室/楼等特征"],
        ["S05 混淆负例", "v0.1 把“王者荣耀”当姓名、“芜湖市图书馆”当地址", "缺少负例约束，词形像人名地名", "提示词加入负例，程序过滤机构名与馆名"],
        ["S08 重复地址", "两版都漏检“赵敏”", "长句里姓名与两次地址混在一起，模型注意力分散", "记为遗留问题，见 8.3 节"],
        ["S09 近似负例", "两版都把“课程编号 13800138000”识别为手机号", "规则只按数字格式判断，无法区分语义", "保留为已知限制，由用户在复核时忽略"],
    ],
    widths=[1.2, 1.9, 2.1, 2.0],
)

heading("7.4 成功标准的达成情况", 2)
table(
    ["标准", "结果", "结论"],
    [
        ["语义类精确率 ≥ 0.80", f"v0.2 为 {ev2['semantic_micro']['precision']:.3f}", "达到"],
        ["语义类召回率 ≥ 0.80", f"v0.2 为 {ev2['semantic_micro']['recall']:.3f}", "达到"],
        ["单条 500 字以内 ≤ 3 秒", f"平均 {ev2['avg_latency_ms'] / 1000:.2f} 秒（含模型冷启动时更高）", "达到"],
        ["模型不可用时可降级", "关闭模型后仍完成检测与导出（见实验 8 图 6）", "达到"],
        ["所有姓名都能识别", "S08 的“赵敏”仍漏检", "未达到，列为遗留问题"],
    ],
    widths=[2.0, 2.6, 1.7],
)

# ===========================================================================

heading("7.5 逐条样例结果", 2)
body("下表给出 v0.2 在 12 条样例上的逐条结果。TP/FP/FN 按语义类与格式类合并统计。")
rows5 = []
for r in ev2["records"]:
    pred = len(r["predicted"])
    fp = len(r["false_positive"])
    fn = len(r["missed"])
    rows5.append([r["id"], r["category"], pred, r["tp"], fp, fn,
                  f"{r['latency_ms']:.0f}"])
table(["编号", "类别", "候选数", "命中", "误报", "漏检", "耗时(ms)"], rows5,
      widths=[0.7, 1.4, 0.9, 0.8, 0.8, 0.8, 1.0], size=9)
body("可以看出，漏检只出现在 S08 这一条长句上；误报集中在 S09 的“课程编号”，属于规则本身无法区分语义的已知限制。")

heading("八、两周迭代与下一步（2.6）")

heading("8.1 第 1 周：可运行初版", 2)
body("第一周完成数据流图上的整条链路和 12 条评测集，提交为 abfd6fa（feat(exp7): 核心AI能力原型 v0.1）。"
     "初版只做“模型返回什么就用什么”，除了重叠去重没有别的校验，目的是先看清模型本身的能力边界。"
     "结果是语义类 F1 为 0.800，误报集中在“原来的地方”“王者荣耀”“芜湖市图书馆”这类词形相似的片段。")

heading("8.2 第 2 周：修订版", 2)
body("第二周改了两处：提示词加入判定规则和三个负例；程序侧加入类型白名单、地址特征检查和重复实体补齐。"
     "提交为 9da9f2c（feat(exp7/exp8): 提示词v2与程序侧校验，接入Web集成层与端到端测试）。"
     "同一批样例复测后，语义类精确率从 0.800 升到 1.000，召回率从 0.800 升到 0.933，误报清零。")
table(
    ["版本", "提示词", "程序校验", "语义类 P / R / F1", "平均耗时"],
    [
        ["v0.1", "v1（简单规则）", "只做重叠去重",
         f"{ev1['semantic_micro']['precision']:.3f} / {ev1['semantic_micro']['recall']:.3f} / {ev1['semantic_micro']['f1']:.3f}",
         f"{ev1['avg_latency_ms']:.0f} ms"],
        ["v0.2", "v2（规则 + 3 个负例）", "白名单 + 地址特征 + 重复补齐",
         f"{ev2['semantic_micro']['precision']:.3f} / {ev2['semantic_micro']['recall']:.3f} / {ev2['semantic_micro']['f1']:.3f}",
         f"{ev2['avg_latency_ms']:.0f} ms"],
    ],
    widths=[0.8, 1.9, 2.0, 1.8, 1.0],
)
body("需要说明的是，v0.2 的 prompt 更长，输入 token 从 1455 增加到 5811，平均耗时也略有上升；"
     "用规则换准确率是有代价的，这一点在换更大模型时需要重新评估。")

heading("8.3 遗留问题与集成任务", 2)
table(
    ["优先级", "问题", "处理方式", "验收方法"],
    [
        ["P0", "长句里多个姓名与地址混排时仍会漏检（S08）", "把长文本按段落切分后分别识别，再合并", "S08 能检出“赵敏”，语义类召回率 ≥ 0.95"],
        ["P1", "模型对同名不同人不做区分", "在候选中标注出现位置，交由用户判断", "同一姓名出现 3 次时仍生成同一编号"],
        ["P1", "冷启动第一次调用约 10 秒", "检测前预热一次，界面显示“模型加载中”", "首次检测耗时 ≤ 5 秒"],
        ["P2", "缺少地址行政级别校验", "引入省市区词典做后置校验", "虚构地址能被标记为可疑"],
    ],
    widths=[0.7, 2.4, 2.0, 1.9],
)
body("集成任务按“能先接上”的顺序排：先接检测接口（实验 8 已完成），再补长文本切分，最后做冷启动预热。"
     "原型目录与配置样例已提交到仓库，路径为 app/ai/；两个版本的提交分别是 abfd6fa 和 9da9f2c。")

# ===========================================================================
heading("九、操作记录")
body("本实验的图形与运行记录编号如下。代码与日志文件保存在 artifacts/ 目录，评测结果可从 eval_*.json 复现。")
table(
    ["编号", "内容", "来源"],
    [
        ["图 1", "原型数据流", "按代码结构绘制"],
        ["图 2", "评测汇总与单条样例输出", "artifacts/exp7_eval_output.txt、exp7_demo_output.txt"],
        ["代码 1", "解析、定位与校验", "app/ai/semantic_detector.py"],
        ["代码 2", "规则优先合并与重复补齐", "app/ai/pipeline.py"],
        ["代码 3", "模型配置", "app/ai/config.json"],
    ],
    widths=[0.8, 2.9, 3.0],
)
body("仓库地址：https://github.com/shaojunyang666/AI-.git（已推送 main 分支）。原型目录 app/ai/，"
     "两个版本的提交为 abfd6fa（v0.1）和 9da9f2c（v0.2），评测集和运行记录见 artifacts/eval_*.json。"
     "实验 9 中通过按句切分和编号上下文判断进一步解决了 S08、S09 两个遗留问题。")

heading("十、实验小结")
body("本原型在规则检测之后使用本地小模型补充姓名和地址识别。选择本地模型是因为项目从实验 3 起将“原文不出本机”作为约束，"
     "原型阶段不为了少量性能差异改变这一边界。")
body("结果表明，直接采用模型输出并不可靠：初版在负例上存在误报，长句中还会漏检。指标从 0.800 提升到 0.966，"
     "主要来自提示词增加判定规则和负例，以及程序侧的类型白名单、地址特征检查和同名实体补齐。"
     "模型生成候选，程序负责校验和过滤，这一分工在两轮迭代中得到验证。")
body("遗留问题包括长句混排和同名不同人。前者属于文本切分问题，后者需要由用户判断。"
     "下一步先补充长文本切分，再将该模块接入实验 4 的界面，即实验 8 的内容。")

out = os.path.join(REPORT_DIR, "实验7-个人软件核心AI能力原型设计与开发.docx")
doc.save(out)
print("saved", out)
