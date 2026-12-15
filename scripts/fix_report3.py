"""修订实验3报告：补齐基本信息、修正图号引用、增加操作记录并润色口语化表述。"""
from __future__ import annotations

import copy
import sys

from docx import Document

src, dst = sys.argv[1], sys.argv[2]
doc = Document(src)
paras = doc.paragraphs


def set_para(p, text):
    if p.runs:
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)


def set_cell(cell, text):
    p = cell.paragraphs[0]
    set_para(p, text)


# 1) 修正追踪表中的图号
t = doc.tables[6]
fixes = {
    '图4入口页': '图7入口页',
    '图5检测复核页': '图8检测复核页',
    '图5、图6': '图8、图9',
    '图7结果页': '图10预览与导出页',
    '图8错误与降级状态': '图11加载与异常状态',
    '图4至图8': '图7至图11',
}
for row in t.rows:
    for cell in row.cells:
        if cell.text.strip() in fixes:
            set_cell(cell, fixes[cell.text.strip()])

# 2) 润色口语化段落
reps = {
    '这次设计只针对实验2定下来的那一条核心流程。': '本次设计围绕实验2确定的核心用户流程展开，仅保留这一条主流程。',
    '整条流程可以拆成下面几步。': '核心流程包含以下步骤：',
    'AI 在这里只承担一件事：提高非结构化实体的识别率。文件解析、最终是否替换、文件导出，都不交给它。': '本项目中AI仅用于提高非结构化实体的识别率；文件解析、最终替换决策和文件导出由普通程序负责。',
    '实验2里只写了“AI 模型”，说法比较笼统，落到架构上必须先定清楚用哪一类模型。这次选择本地中文命名实体识别模型，不走生成式 LLM。以后如果确实要接 LLM，也只允许它返回结构化的候选项，并且要经过文本跨度校验和人工确认。': '实验2中仅使用了“AI模型”的笼统表述。为使架构可落地，本设计采用本地中文命名实体识别模型，不使用生成式LLM；如后续接入LLM，仅允许其返回结构化候选，并须通过跨度校验和人工确认。',
    '这张表正着、反着都能用：顺着看，每条核心需求都能找到对应的模块、接口、界面和验收条件；倒着看，每个设计模块也能追到至少一条需求。': '该表同时支持正向追踪和反向检查：正向可确认每条核心需求对应的模块、接口、界面和验收条件；反向可由每个设计模块追溯到至少一条需求。',
    'MVP 不设用户账户，不接远程数据库，原文也不会写进持久化存储。': 'MVP不设用户账户，不接入远程数据库，原始文本不写入持久化存储。',
    '接口统一走本地 HTTP 和 JSON：文件上传用 multipart/form-data，其余用 application/json。': '接口采用本地HTTP和JSON：文件上传使用multipart/form-data，其余接口使用application/json。',
    '为了少暴露一次敏感文本，接口不再返回候选项的原文，界面直接用已加载的任务正文和起止位置做高亮。': '接口不返回候选项原文，界面依据已加载的任务正文和起止位置进行高亮。',
    '这时返回 415 Unsupported Media Type。界面停留在当前页，提示原因并给出重新选择文件的按钮，不会创建一个空任务。': '此时返回415 Unsupported Media Type。界面停留在当前页，提示原因并提供重新选择文件按钮，不创建空任务。',
    '模型失败不应该把整个检测接口一起拖垮。': '模型失败时，检测接口仍应返回可用结果。',
    '检查范围是实验2里的 US-01 至 US-05、FR-01 至 FR-09、主要非功能需求以及 AC-01 至 AC-06，具体做法如下。': '检查范围为实验2中的US-01至US-05、FR-01至FR-09、主要非功能需求以及AC-01至AC-06，具体做法如下。',
    '实验2的核心需求基本都能对应到架构模块、核心数据、接口、流程和界面，也没有找到缺少需求来源的主要功能。还剩两处风险，要等到开发阶段才能真正验证。': '实验2的核心需求均可映射到架构模块、核心数据、接口、流程和界面，未发现缺少需求来源的主要功能。仍有两项风险需在开发阶段验证。',
    '这两点不阻塞基础流程的开发。如果模型效果或 DOCX 格式处理达不到要求，就分别退回到“规则加手动标注”和“优先导出 TXT”。': '这两项风险不阻塞基础流程开发。若模型效果或DOCX格式处理不满足要求，分别降级为“规则加手动标注”和“优先导出TXT”。',
    '这次的任务是把实验2那份需求说明，变成后面能直接照着写代码的架构、模块划分、数据对象、接口、流程和界面原型。最后的方案是本地 Web 应用加分层的结构，用 FastAPI 提供本地接口，把文件解析、规则检测、AI 识别、候选复核、替换和导出拆成彼此独立的模块。': '本实验将实验2的需求说明转换为可指导开发的架构、模块划分、数据对象、接口、流程和界面原型。最终方案为本地Web应用与分层架构，使用FastAPI提供本地接口，将文件解析、规则检测、AI识别、候选复核、替换和导出划分为独立模块。',
    '分工上，凡是能确定、能重复验证的事情都交给普通程序：文件校验、规则识别、跨度校验、一致替换、导出。本地 AI 模型只补姓名、称呼、自然语言地址这类语义候选，而且它的输出不能直接改文档，必须先通过程序校验，再由用户确认。模型不可用时退回规则和手动标注，流程照样能走完。': '由普通程序负责可确定、可重复验证的操作，包括文件校验、规则识别、跨度校验、一致替换和导出；本地AI模型仅补充姓名、称呼、自然语言地址等语义候选。模型输出不能直接修改文档，必须先经程序校验并由用户确认；模型不可用时退回规则和手动标注流程。',
    '设计检查时发现了几个问题：实验2里对 AI 的表述太宽，容易被理解成在线生成式模型；DOCX 格式到底保留到什么程度没说清；原文怎么保存也没交代；空结果会不会被误读成“文档安全”；同名实体能不能直接合并。这些问题都在表里写了对应的调整。改完之后，实验2的核心价值还在，实现范围也控制在一个人一学期内做得完、测得了的范围内。': '设计检查发现并处理了以下问题：实验2对AI的表述较宽，易被理解为在线生成式模型；DOCX格式保留范围不明确；原文保存方式未说明；空结果可能被误读为“文档安全”；同名实体的合并规则不清晰。调整后保留了实验2的核心价值，并将实现范围控制在个人一学期可完成、可验证的范围内。',
}
count = 0
for p in paras:
    t = p.text.strip()
    if t in reps:
        set_para(p, reps[t])
        count += 1

# 3) 基本信息补充实验名称、实验日期
info = doc.tables[0]
last_tr = info.rows[-1]._tr
for label, value in (("实验名称", "软件架构与界面设计"), ("实验日期", "2026 年 11 月 24 日")):
    new_tr = copy.deepcopy(last_tr)
    info._tbl.append(new_tr)
    row = info.rows[-1]
    set_cell(row.cells[0], label)
    set_cell(row.cells[1], value)

# 4) 增加操作记录一节，并把实验小结改为十七
summary = None
for p in paras:
    if p.text.strip() == "十六、实验小结":
        summary = p
        break
if summary is None:
    raise SystemExit("未找到实验小结")
# 用小结段作为标题模板
heading_el = copy.deepcopy(summary._p)
summary._p.addprevious(heading_el)
summary_p = next(p for p in doc.paragraphs if p._p is heading_el)
set_para(summary_p, "十六、操作记录")
# 找一段正文作为模板
body_tpl = next(p for p in doc.paragraphs if p.text.strip().startswith("用户粘贴文本或导入TXT、DOCX文件"))
body_tpl._p  # keep
insert_after = heading_el
for text in [
    "设计过程记录：2026年11月24日完成报告修订，图1至图11均已编号并在正文引用；系统上下文图、总体架构图、数据类图、活动图、状态图、页面结构图和界面原型图保存在 report 目录，设计说明见对应图题。",
    "仓库地址：https://github.com/shaojunyang666/AI-.git；文件路径：report/24111802044 邵俊杨 实验3：软件架构与界面设计.pdf；对应提交：d74c931（实验1—5报告入库）、7f912b7（后续安全加固）。",
    "图号引用按正文实际图片修正：入口页为图7，检测与复核页为图8，手动标注弹窗为图9，预览与导出页为图10，加载、空数据和异常状态为图11。",
]:
    el = copy.deepcopy(body_tpl._p)
    insert_after.addnext(el)
    insert_after = el
    newp = next(p for p in doc.paragraphs if p._p is el)
    set_para(newp, text)
    for r in newp.runs:
        r.italic = False
set_para(summary, "十七、实验小结")

# 5) 缩放超宽表格，避免右侧文字被裁掉
from docx.oxml.ns import qn
for tab in doc.tables:
    for row in tab.rows:
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn('w:cantSplit')) is None:
            trPr.append(row._tr.makeelement(qn('w:cantSplit'), {}))
    grid = tab._tbl.tblGrid.findall(qn('w:gridCol'))
    widths = [int(g.get(qn('w:w'))) for g in grid]
    total = sum(widths)
    target = 8300  # 页面宽 21cm 减左右页边距 3.175cm 后的正文宽
    tbl_w = tab._tbl.tblPr.find(qn('w:tblW'))
    declared = int(tbl_w.get(qn('w:w'))) if tbl_w is not None and tbl_w.get(qn('w:w')) else total
    if total > target or declared > target:
        scaled = [max(1, round(w * target / total)) for w in widths]
        scaled[-1] += target - sum(scaled)
        for g, w in zip(grid, scaled):
            g.set(qn('w:w'), str(w))
        if tbl_w is not None:
            tbl_w.set(qn('w:w'), str(target))
            tbl_w.set(qn('w:type'), 'dxa')
        for row in tab.rows:
            for idx, cell in enumerate(row.cells):
                tcW = cell._tc.tcPr.find(qn('w:tcW')) if cell._tc.tcPr is not None else None
                if tcW is not None and idx < len(scaled):
                    tcW.set(qn('w:w'), str(scaled[idx]))
                    tcW.set(qn('w:type'), 'dxa')
    # 检查发现/设计调整表单独分配列宽，避免编号列过窄
    if len(tab.columns) == 3 and tab.rows and tab.rows[0].cells[1].text.strip() == '检查发现':
        custom = [900, 2500, 4900]
        for g, w in zip(grid, custom):
            g.set(qn('w:w'), str(w))
        if tbl_w is not None:
            tbl_w.set(qn('w:w'), str(sum(custom)))
            tbl_w.set(qn('w:type'), 'dxa')
        for row in tab.rows:
            for idx, cell in enumerate(row.cells):
                tcW = cell._tc.tcPr.find(qn('w:tcW')) if cell._tc.tcPr is not None else None
                if tcW is not None:
                    tcW.set(qn('w:w'), str(custom[idx] if idx < len(custom) else 0))
                    tcW.set(qn('w:type'), 'dxa')

doc.save(dst)
print("saved", dst, "polished", count)
