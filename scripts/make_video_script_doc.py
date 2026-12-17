"""把演示视频录制步骤与稿子 Markdown 转成 DOCX。"""
from __future__ import annotations

import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "report", "24软件工程一班-24111802044-邵俊杨-演示视频录制步骤与稿子.md")
OUT = os.path.join(BASE, "report", "24软件工程一班-24111802044-邵俊杨-演示视频录制步骤与稿子.docx")

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
sec = doc.sections[0]
sec.left_margin = Inches(1.0)
sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.9)
sec.bottom_margin = Inches(0.9)


def set_font(run, east="宋体", ascii_="Times New Roman", size=11, bold=False):
    run.font.name = ascii_
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    run.font.bold = bold


text = open(SRC, encoding="utf-8").read().splitlines()
in_code = False
code_lines = []
for line in text:
    s = line.rstrip()
    if s.startswith("```"):
        if in_code:
            for cl in code_lines:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.left_indent = Inches(0.2)
                r = p.add_run(cl if cl else " ")
                set_font(r, ascii_="Consolas", size=9.5)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            code_lines = []
            in_code = False
        else:
            in_code = True
        continue
    if in_code:
        code_lines.append(s)
        continue
    if not s.strip():
        continue
    s = s.replace("**", "").replace("`", "")
    if s.startswith("# "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(8)
        r = p.add_run(s[2:])
        set_font(r, east="黑体", size=16, bold=True)
    elif s.startswith("## "):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(s[3:])
        set_font(r, east="黑体", size=13, bold=True)
    elif s.startswith("### "):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(s[4:])
        set_font(r, east="黑体", size=11.5, bold=True)
    elif s.startswith("> "):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(s[2:])
        set_font(r, size=10.5)
        r.italic = True
    elif re.match(r"^\d+\.\s", s) or s.startswith("- "):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(s)
        set_font(r, size=10.8)
    else:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(s)
        set_font(r, size=11)

doc.save(OUT)
print("saved", OUT)
