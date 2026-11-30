"""把运行记录渲染成终端风格的截图（深色背景），用于实验报告。"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts")
FONT = r"C:\Windows\Fonts\simhei.ttf"


def render_terminal(text_path: str, out_path: str, title: str, max_chars: int = 82):
    with open(text_path, encoding="utf-8") as f:
        content = f.read().rstrip("\n")

    lines: list[str] = []
    for raw in content.splitlines():
        if raw == "":
            lines.append("")
            continue
        while len(raw) > max_chars:
            lines.append(raw[:max_chars])
            raw = raw[max_chars:]
        lines.append(raw)

    font = ImageFont.truetype(FONT, 15)
    line_h = 21
    pad = 20
    title_h = 34
    width = 1120
    height = pad + title_h + line_h * len(lines) + pad
    img = Image.new("RGB", (width, height), (18, 22, 30))
    d = ImageDraw.Draw(img)
    d.text((pad, pad), title, font=font, fill=(116, 180, 116))
    y = pad + title_h
    for ln in lines:
        color = (205, 214, 224)
        if ln.startswith(">>>") or ln.startswith("="):
            color = (255, 210, 120)
        elif "error" in ln.lower() or "失败" in ln or "拒绝" in ln:
            color = (235, 130, 130)
        d.text((pad, y), ln, font=font, fill=color)
        y += line_h
    img.save(out_path)
    print("saved", out_path)


if __name__ == "__main__":
    render_terminal(
        os.path.join(ART, "run_normal.txt"),
        os.path.join(ART, "terminal_normal.png"),
        "python -m app.agent.cli --mock --auto-confirm yes  （正常流程）",
    )
    render_terminal(
        os.path.join(ART, "run_normal.log"),
        os.path.join(ART, "terminal_log.png"),
        "logs/agent.log  （脱敏日志，不含敏感值）",
    )
    print("DONE")
