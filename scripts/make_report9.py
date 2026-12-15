"""生成实验9实验报告 DOCX。"""
from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts", "exp9")
CASES_PATH = os.path.join(BASE, "app", "ai", "eval", "exp9_cases.json")
MEDIA = os.path.join(os.path.dirname(BASE), "report_media9")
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


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


res = {}
for v in ("baseline", "r1", "r2"):
    res[v] = load_json(os.path.join(ART, f"results_{v}.json"))
stab = {v: load_json(os.path.join(ART, f"stability_{v}.json")) for v in ("baseline", "r2")}
cases = load_json(CASES_PATH)["cases"]

# ===========================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("实验 9：Harness 可靠性与迭代优化")
_set_font(r, east=EAST_HEAD, size=18, bold=True)

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.paragraph_format.space_after = Pt(12)
r = sub.add_run("AI 对话与文档隐私脱敏助手 · 评测、两轮优化与回归")
_set_font(r, east=EAST_HEAD, size=11.5)

heading("一、基本信息")
table(
    ["项目", "内容"],
    [
        ["项目名称", "AI 对话与文档隐私脱敏助手"],
        ["学生姓名", "邵俊杨"],
        ["班级", "24 软件工程一班"],
        ["学号", "24111802044"],
        ["实验名称", "Harness 可靠性与迭代优化"],
        ["文档版本", "V1.0"],
        ["前置文档", "实验 7 核心 AI 原型、实验 8 AI 能力与软件系统集成"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git"],
        ["实验日期", "2026 年 12 月 15 日"],
    ],
    widths=[1.5, 5.0],
)

heading("二、实验目的")
for s in [
    "1. 建立可重复执行的评测，使用测试集和运行记录检查 AI 软件质量。",
    "2. 根据测试结果调整 Prompt、上下文、检索、工具接口或控制逻辑，并比较版本变化。",
    "3. 通过回归与重复运行，说明当前软件的适用范围、稳定性和已知限制。",
]:
    body(s)

# ===========================================================================
heading("三、评测的质量目标与测试集（2.1）")

heading("3.1 质量目标", 2)
body("实验 8 的集成版本已经能完成“输入—检测—复核—导出”，但之前只有零散的端到端用例，"
     "没有从质量角度检查检测结果是否稳定。这次先定下可以直接判定的目标，再按目标写测试集。")
table(
    ["目标", "判断条件", "对应用例"],
    [
        ["输出结构完整", "检测结果包含 type、start、end、confidence、source；返回 mode 与 warnings", "E01–E14、E19"],
        ["实体正确", "期望的姓名、地址、手机号、邮箱、身份证号都出现，类型和跨度一致，重复实体按次数计数", "E01–E09、E13"],
        ["边界与负例", "“原来的地方”、机构名、称谓、普通地名和编号数字不产生候选", "E04、E10–E14"],
        ["错误输入", "空文本、超长文本返回 400 和明确的错误码", "E15、E16"],
        ["状态约束", "未复核导出、取消后检测返回 409；复核后导出可生成占位符", "E17、E18、E20"],
        ["模型降级", "模型不可用时返回规则模式和非空提示", "E19"],
        ["重复稳定", "关键用例在基线版和最终版各运行 3 次，通过情况一致", "E01、E07、E13、E19"],
    ],
    widths=[1.1, 4.0, 1.4],
    size=9,
)

heading("3.2 测试集", 2)
body("测试集共 20 条，保存在 app/ai/eval/exp9_cases.json。用例沿用实验 7、8 的样例并补充接口和状态条款，"
     "分为正常文本、边界、负例、异常接口、状态和降级六类。每条用例有编号、类别、输入、期望结果和判断规则。")
table(
    ["编号", "类别", "输入摘要", "期望结果或判断规则"],
    [
        ["E01", "正常", "张伟的手机号、邮箱和地址", "四类实体都检出"],
        ["E02", "正常", "张伟出现两次，另有手机号", "张伟×2 + 手机号"],
        ["E03", "正常", "身份证号、李静、软件园地址", "身份证号 + 姓名 + 地址"],
        ["E04", "边界", "小王，住在原来的地方", "姓名；地址不能是“原来的地方”"],
        ["E05", "正常", "王老师，邮箱 teacher@example.com", "姓名 + 邮箱"],
        ["E06", "正常", "Tom、陈晨、电话和上海地址", "两个姓名 + 电话 + 地址"],
        ["E07", "边界", "两次出现同一地址，收件人赵敏", "赵敏 + 地址×2"],
        ["E08", "正常", "刘洋、电话、邮箱、南京地址", "四类实体都检出"],
        ["E09", "正常", "李老师、王经理、会议室、电话", "两个姓名 + 地址 + 电话"],
        ["E10", "负例", "王者荣耀、芜湖市图书馆", "无候选"],
        ["E11", "负例", "请老师帮忙、经理确认", "无候选（单独称谓不算姓名）"],
        ["E12", "边界", "安徽师范大学花津校区", "无候选（没有门牌/楼栋）"],
        ["E13", "负例", "课程编号 13800138000，刘洋", "刘洋 + 邮箱；不能报手机号"],
        ["E14", "边界", "扫描件，内容人工查看", "无候选"],
        ["E15", "异常", "空白文本", "400 INVALID_INPUT"],
        ["E16", "异常", "50001 个字符", "400 TEXT_TOO_LONG"],
        ["E17", "状态", "检测后直接导出", "409 REVIEW_INCOMPLETE"],
        ["E18", "状态", "取消任务后再次检测", "409 TASK_CANCELLED"],
        ["E19", "降级", "模型不可用，文本含手机号和邮箱", "rules_only、warnings 非空、规则候选保留"],
        ["E20", "状态", "检测、确认、导出含姓名手机号邮箱的文本", "占位符出现，原值消失"],
    ],
    widths=[0.55, 0.65, 2.15, 2.85],
    size=8.5,
)

# ===========================================================================
heading("四、评测与执行记录（2.2）")

heading("4.1 执行方式", 2)
body("评测脚本是 app/ai/evaluate_exp9.py。每次运行先读取用例 JSON，再按用例类型执行：检测类调用 run_pipeline，"
     "与 Web 检测接口使用同一个函数；错误输入、状态、降级和导出类通过 FastAPI 测试客户端调用接口。"
     "脚本把结果逐条写入 artifacts/exp9/results_<版本>.json。")
code_block("""cases = load("app/ai/eval/exp9_cases.json")
for case in cases:
    result = run_case(client, case)       # 调用检测函数或接口
    check = judge(case, result)          # 按期望字段/跨度/状态码判断
    save({id, run_id, input, output, latency_ms, passed, reason, trace})""")
body("需要人工判断的开放式回答没有出现在本轮测试集中，所有用例都由程序按固定规则判断；"
     "结果 JSON 中仍保留 manual_judgement 字段，后续增加开放式问题时可以直接填写。")

heading("4.2 执行记录字段", 2)
table(
    ["字段", "内容"],
    [
        ["id / run_id", "用例编号和本次运行编号"],
        ["task_id", "Web 接口创建的任务编号；检测类用运行编号代替"],
        ["input / output", "输入文本和检测到的候选；导出类保存导出文本"],
        ["latency_ms", "单条用例耗时；检测类包含规则和模型调用"],
        ["passed / reason", "是否通过及未通过时缺少、多出或禁止命中的具体项"],
        ["trace", "执行步骤、模式、模型状态；出错时保留错误信息"],
        ["prompt_tokens / completion_tokens", "模型调用返回的输入、输出 token（若接口提供）"],
    ],
    widths=[1.6, 4.8],
    size=9,
)
body("汇总口径：通过率 = 通过条数 ÷ 20；平均耗时同时给出 20 条全部用例和 14 条检测类用例两种口径。"
     "E15、E16 是参数校验失败，E19 是主动模拟降级，这几条也计入总平均耗时；本次运行没有模型超时样例。")

# ===========================================================================
heading("五、基线运行与失败分类（2.3）")

heading("5.1 基线配置", 2)
body("基线取实验 8 的集成版本，提交 f9ace77。模型为本地 Ollama 的 qwen2.5:1.5b，提示词为 v2，"
     "检测流程是规则检测加本地模型语义识别，再经过程序侧类型白名单、地址特征检查和重复实体补齐；"
     "未启用答案缓存，任务数据只存在进程内存。")
table(
    ["项目", "基线值"],
    [
        ["Commit", "f9ace77"],
        ["模型 / 服务", "qwen2.5:1.5b / 本地 Ollama"],
        ["Prompt", "app/ai/prompts/semantic_v2.txt"],
        ["测试集", "app/ai/eval/exp9_cases.json（20 条）"],
        ["主要参数", "temperature=0.0，max_tokens=512，timeout=60s"],
    ],
    widths=[1.5, 4.9],
    size=9,
)

heading("5.2 基线结果", 2)
s = res["baseline"]["summary"]
table(
    ["总条数", "通过", "未通过", "通过率", "全部平均耗时", "检测类平均耗时"],
    [[s["total"], s["passed"], s["failed"], f"{s['pass_rate'] * 100:.0f}%",
      f"{s['avg_latency_ms_all']:.1f} ms", f"{s['avg_latency_ms_detect']:.1f} ms"]],
    widths=[0.7, 0.7, 0.8, 0.8, 1.4, 1.4],
    size=9,
)
body(f"基线共 20 条，18 条通过、2 条未通过，通过率 90%。20 条总平均耗时 {s['avg_latency_ms_all']:.1f} ms，"
     f"14 条检测类平均耗时 {s['avg_latency_ms_detect']:.1f} ms；检测类累计输入 token {s['prompt_tokens']}、"
     f"输出 token {s['completion_tokens']}。")
table(
    ["用例", "期望", "实际与差异", "可能出错环节"],
    [
        ["E07", "赵敏 + 地址×2", "地址检出两处，缺少“赵敏”", "模型对多分句文本的注意力，整句处理时漏掉收件人"],
        ["E13", "刘洋 + 邮箱；不报手机号", "多出 PHONE:13800138000，命中禁止项", "规则检测器只按数字格式判断，未看前面的“课程编号”"],
    ],
    widths=[0.55, 1.4, 2.2, 2.3],
    size=9,
)
body("按用户影响排序，E07 是漏检，可能让姓名留在分享材料里，影响更大；E13 是误报，用户可以在复核页忽略，"
     "但会增加一次操作。E13 的修改只涉及规则函数、风险小，先作为第一轮；E07 需要调整输入处理，放到第二轮。")

# ===========================================================================
heading("六、优化假设与两轮迭代（2.4）")
table(
    ["项目", "第一轮", "第二轮"],
    [
        ["问题用例", "E13", "E07"],
        ["原因假设", "11 位数字前有“课程编号”等词，规则没有排除", "多分句文本整体送给模型，模型漏掉一处姓名"],
        ["修改内容", "规则检测器增加编号上下文判断", "按句号、分号等切分，分块调用模型后还原偏移并合并"],
        ["预期变化", "E13 转为通过，其他用例不退化", "E07 检出赵敏，其他用例不退化"],
        ["实际结果", "19/20 通过，仅 E07 未通过", "20/20 通过"],
        ["提交", "0407fe5", "407c679"],
    ],
    widths=[1.0, 2.65, 2.75],
    size=9,
)

heading("6.1 第一轮：编号类数字", 2)
body("E13 的输入是“课程编号 13800138000，参加培训的是刘洋，他的邮箱是 liuyang@test.cn”。"
     "规则检测器之前只要看到 1 开头、11 位数字就报手机号，没有看前面的词。修改是在 rule_detector.py 增加"
     "前缀判断：如果数字前紧邻“课程编号、订单编号、订单号、工号、学号、员工编号、编号”等词，就不按手机号处理。"
     "修改后先跑单元测试，再跑完整 20 条，E13 通过，E07 仍未通过，其他用例没有出现回退。")
code_block("""_IDENTIFIER_BEFORE = re.compile(r"(?:课程编号|订单编号|订单号|工号|学号|员工编号|编号)\\s*$")

def _is_identifier_number(text, position):
    prefix = text[max(0, position - 12):position]
    return bool(_IDENTIFIER_BEFORE.search(prefix))""")
body("这一轮没有改 Prompt 和模型，只改了规则控制逻辑，所以输入和输出 token 与基线相同，"
     "平均耗时从 435.4 ms 变为 451.2 ms，差异主要来自本次运行时的波动。")

heading("6.2 第二轮：多句文本分块", 2)
body("E07 的文本用分号隔开了两个分句，收件人“赵敏”在第一个分句，模型整句处理时只返回了地址。"
     "第二轮在 pipeline.py 增加 _split_chunks：按句号、分号、问号、叹号和换行切分，"
     "每块单独调用模型，再把块内偏移加上块起始位置，最后按原来的合并规则去重。"
     "只有一个句子时不切分，避免无谓增加调用。")
code_block("""for match in re.finditer(r"[^。！？；\\n]+[。！？；\\n]?", text):
    chunks.append((match.start(), match.group()))
for offset, chunk in chunks:
    part = detector.detect(chunk)
    for e in part.entities:
        entities.append(SemanticEntity(e.type, e.start + offset, e.end + offset, e.confidence))""")
body("复测后 E07 检出“赵敏”和两处地址，20 条全部通过。代价是多句文本会多调用一次模型："
     "检测类平均耗时从 597.9 ms 升到 625.0 ms（本次运行数据），输入 token 从 6805 增到 7264，"
     "输出 token 从 696 增到 717。这个增加在可接受范围内，但换到更长的文档时需要重新测。")

heading("6.3 三版逐条对比", 2)
body("下面按用例编号列出基线和两个修改版的结果；“通过”表示程序判断通过，“未通过”表示至少有一项检查不满足。")
cmp_rows = []
for c in cases:
    cid = c["id"]
    b = next(r for r in res["baseline"]["results"] if r["id"] == cid)
    r1 = next(r for r in res["r1"]["results"] if r["id"] == cid)
    r2 = next(r for r in res["r2"]["results"] if r["id"] == cid)
    note = ""
    if cid == "E07":
        note = "基线缺赵敏；第二轮通过"
    elif cid == "E13":
        note = "基线误报手机号；第一轮通过"
    cmp_rows.append([cid, "通过" if b["passed"] else "未通过", "通过" if r1["passed"] else "未通过",
                     "通过" if r2["passed"] else "未通过", note])
table(["编号", "基线 f9ace77", "第一轮 0407fe5", "第二轮 407c679", "说明"], cmp_rows,
      widths=[0.6, 0.95, 0.95, 0.95, 2.6], size=8.5)

# ===========================================================================
heading("七、回归与稳定性检查（2.5）")

heading("7.1 回归结果", 2)
body("每轮修改后都重跑完整 20 条，不是只跑改动的用例。第一轮新增通过 E13，E07 仍未通过；第二轮新增通过 E07，"
     "没有由通过变为未通过的用例。三版的总表如下。")
summary_rows = []
for v, name in (("baseline", "基线 f9ace77"), ("r1", "第一轮 0407fe5"), ("r2", "第二轮 407c679")):
    sm = res[v]["summary"]
    summary_rows.append([name, f"{sm['passed']}/{sm['total']}", f"{sm['pass_rate'] * 100:.0f}%",
                         f"{sm['avg_latency_ms_all']:.1f} ms", f"{sm['avg_latency_ms_detect']:.1f} ms",
                         f"{sm['prompt_tokens']} / {sm['completion_tokens']}"])
table(["版本", "通过", "通过率", "全部平均耗时", "检测类平均耗时", "输入/输出 token"], summary_rows,
      widths=[1.35, 0.7, 0.65, 1.0, 1.1, 1.2], size=8.5)

heading("7.2 数据初始化与运行条件", 2)
bullet("三轮分别启动独立的 Python 进程，任务存储 TASKS 从空开始；每个用例创建新任务，不共用上一轮的结果。")
bullet("检测类直接调用 run_pipeline；状态类用例通过新任务编号调用接口，用例之间串行执行，不并发，避免状态混用。")
bullet("不启用结果缓存，也不保留跨用例的会话或历史消息；E19 在 finally 中恢复 AI_FORCE_DOWN 开关。")
bullet("本地模型服务在执行前已启动，表中耗时是服务预热后的单次检测耗时，不包含模型冷启动；冷启动问题见实验 7。")

heading("7.3 重复运行", 2)
body("选择 E01（正常）、E07（第二轮修改点）、E13（第一轮修改点）和 E19（降级）在基线和最终版各运行 3 次。"
     "基线中 E01、E19 三次都通过，E07、E13 三次都未通过；最终版四次用例均三次通过。")
stab_rows = []
for cid in ("E01", "E07", "E13", "E19"):
    b = [r for r in stab["baseline"]["runs"] if r["id"] == cid]
    f = [r for r in stab["r2"]["runs"] if r["id"] == cid]
    stab_rows.append([cid,
                      f"{sum(1 for r in b if r['passed'])}/3",
                      f"{sum(1 for r in f if r['passed'])}/3",
                      f"{sum(r['latency_ms'] for r in b) / len(b):.0f} ms",
                      f"{sum(r['latency_ms'] for r in f) / len(f):.0f} ms"])
table(["用例", "基线通过", "最终版通过", "基线平均耗时", "最终版平均耗时"], stab_rows,
      widths=[0.7, 1.0, 1.0, 1.5, 1.6], size=9)

# ===========================================================================
heading("八、可靠性结论（2.6）")
table(
    ["质量目标", "判断条件与证据", "达到情况"],
    [
        ["输出结构完整", "E01–E14、E19 的检测结果都含 type/start/end/confidence/source 和 mode、warnings", "达到"],
        ["实体正确", "第二轮 E01–E09、E13 全部通过；E07 的姓名和重复地址均检出", "达到（限于本测试集）"],
        ["边界与负例", "E04、E10–E14 未产生禁止候选；E13 不再把课程编号当手机号", "达到"],
        ["错误输入", "E15、E16 均返回 400，错误码分别为 INVALID_INPUT、TEXT_TOO_LONG", "达到"],
        ["状态与取消", "E17、E18 均返回 409；E20 复核后导出占位符正确，原值消失", "达到"],
        ["模型降级", "E19 通过 AI_FORCE_DOWN 模拟不可用，返回 rules_only 且 warnings 非空", "达到"],
        ["重复稳定", "E01、E07、E13、E19 最终版各 3 次全部通过；基线 E07、E13 为 0/3", "达到"],
        ["可重复执行", "同一命令可重跑，结果按版本保存为 JSON，判断规则不变", "达到"],
    ],
    widths=[1.1, 4.1, 1.3],
    size=9,
)
body("需要说明适用范围：测试集只有 20 条虚构中文文本，模型是本地 qwen2.5:1.5b，未覆盖真实 DOCX/PDF、图片和扫描件、"
     "真实网络超时、云端模型限流以及长文档切分后的整体效果。E19 是主动模拟降级，不是实际杀掉模型服务。"
     "另外，分块只按句子切，长段落仍可能超过模型一次处理的能力。")

heading("8.1 仓库与版本", 2)
table(
    ["内容", "路径或 Commit"],
    [
        ["基线（实验 8 集成版）", "f9ace77"],
        ["测试集与评测脚本", "app/ai/eval/exp9_cases.json、app/ai/evaluate_exp9.py（提交 1d9a845）"],
        ["第一轮结果", "artifacts/exp9/results_r1.json（代码提交 0407fe5）"],
        ["第二轮结果", "artifacts/exp9/results_r2.json（代码提交 407c679）"],
        ["稳定性和日志", "artifacts/exp9/stability_baseline.json、stability_r2.json、run_r2.txt、pytest_r2.txt"],
        ["仓库地址", "https://github.com/shaojunyang666/AI-.git（已推送到 main 分支）"],
    ],
    widths=[1.5, 5.0],
    size=9,
)

# ===========================================================================
heading("九、操作记录")
body("本次评测和修改的操作记录编号如下。图 1 是评测流程和三版配置，图 2 是第二轮完整评测、单元测试和提交记录的命令行输出。")
table(
    ["编号", "内容", "来源"],
    [
        ["图 1", "评测流程与三轮配置", "artifacts/exp9/media/fig9_flow.png"],
        ["图 2", "第二轮评测、pytest 与 git log 输出", "artifacts/exp9/media/fig9_terminal.png"],
        ["代码 1", "评测脚本主流程", "app/ai/evaluate_exp9.py"],
        ["代码 2", "分块函数", "app/ai/pipeline.py"],
        ["代码 3", "编号上下文判断", "app/detectors/rule_detector.py"],
        ["日志 1", "逐条结果与 trace", "artifacts/exp9/results_baseline.json、results_r1.json、results_r2.json"],
    ],
    widths=[0.7, 2.7, 3.2],
    size=9,
)
picture(os.path.join(MEDIA, "fig9_flow.png"), 6.2, "图 1 实验 9 评测流程与三轮版本配置")
picture(os.path.join(MEDIA, "fig9_terminal.png"), 6.2, "图 2 第二轮评测、pytest 与 git log 输出")

heading("十、实验小结")
body("这次先把实验 8 的集成版本固定为基线，整理出 20 条用例和一套自动判断规则。基线通过 18 条，"
     "未通过的是 E07 缺少姓名和 E13 把课程编号当成手机号。两条问题分别出在模型输入组织和规则上下文判断上，"
     "所以两轮没有改 Prompt 和模型，只改了控制逻辑。")
body("第一轮把编号类数字从手机号检测中排除；第二轮把多分句文本按句切分，再合并候选并还原偏移。"
     "最终版本 20 条全部通过，关键用例重复 3 次的结果稳定；代价是多句文本多一次模型调用，输入 token 和检测耗时都有增加。"
     "这说明当前版本在这批样例上可用，但不能据此说所有文本都能可靠处理。")
body("目前未覆盖真实文件、图片扫描、云端模型失败和长文档效果，后续如果要把这些场景纳入，需要把测试集从文本扩展到接口和文件，"
     "同时记录真实模型多次运行的结果。")

out = os.path.join(REPORT_DIR, "实验9-Harness可靠性与迭代优化.docx")
doc.save(out)
print("saved", out)
