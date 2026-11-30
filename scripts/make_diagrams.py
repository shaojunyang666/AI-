"""生成实验报告用图：Agent 循环图 + Harness 模块图。"""
from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, "artifacts")
os.makedirs(ART, exist_ok=True)

# 选择可用中文字体
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]
FONT = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)
if FONT:
    matplotlib.rcParams["font.family"] = "sans-serif"
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
    from matplotlib import font_manager
    font_manager.fontManager.addfont(FONT)
plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, text, fc="#E8F1FB", ec="#2B6CB0", fs=10, lw=1.6, weight="normal"):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                       boxstyle="round,pad=0.02,rounding_size=0.12",
                       fc=fc, ec=ec, lw=lw, zorder=2)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            zorder=3, fontweight=weight)


def diamond(ax, x, y, w, h, text, fc="#FFF4E5", ec="#C05621", fs=9.5):
    pts = [(x - w / 2, y), (x, y + h / 2), (x + w / 2, y), (x, y - h / 2)]
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=1.6, zorder=2))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, zorder=3)


def arrow(ax, p1, p2, color="#2B6CB0", lw=1.6, style="-|>", label=None,
          label_pos=(0, 0), fs=8.5):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14,
                        color=color, lw=lw, zorder=1)
    ax.add_patch(a)
    if label:
        ax.text(p1[0] + (p2[0] - p1[0]) / 2 + label_pos[0],
                p1[1] + (p2[1] - p1[1]) / 2 + label_pos[1],
                label, fontsize=fs, color=color, ha="center", va="center",
                zorder=4, bbox=dict(fc="white", ec="none", pad=0.2))


def make_loop_diagram():
    fig, ax = plt.subplots(figsize=(11, 11.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 13.6)
    ax.axis("off")
    X = 5.0  # 主轴 x

    # 主轴节点
    box(ax, X, 13.0, 4.6, 0.9, "接收目标：用户文本 + 指令", fc="#E8F1FB")
    box(ax, X, 11.7, 4.6, 0.9, "创建任务 · 组织上下文\n(system / tools / messages)")
    diamond(ax, X, 10.4, 4.4, 1.05, "① 停止检查\n步数 ≤ max_steps 且未超总时限", fc="#F0FDF4", ec="#2F855A")
    box(ax, X, 9.1, 4.6, 0.9, "调用模型（函数调用）\n超时 · 重试上限")
    diamond(ax, X, 7.8, 4.0, 1.0, "模型返回工具调用？")
    box(ax, X, 6.5, 4.8, 0.9, "② 程序校验：工具名 + 参数\n（白名单 / Schema）", fc="#FDE8E8", ec="#C53030")
    diamond(ax, X, 5.3, 3.8, 1.0, "工具需修改数据？")
    diamond(ax, X, 4.0, 4.0, 1.05, "③ 人工确认\n同意 / 拒绝 / 超时", fc="#FDF7E6", ec="#B7791F")
    box(ax, X, 2.6, 4.0, 0.85, "执行工具（工具超时）")
    box(ax, X, 1.3, 4.4, 0.85, "回传工具结果 · 加入上下文")

    # 主轴箭头
    arrow(ax, (X, 12.55), (X, 12.15))
    arrow(ax, (X, 11.25), (X, 10.95))
    arrow(ax, (X, 9.88), (X, 9.55))
    arrow(ax, (X, 8.6), (X, 8.3))
    arrow(ax, (X, 7.3), (X, 6.95))
    arrow(ax, (X, 6.05), (X, 5.8))
    arrow(ax, (X, 4.8), (X, 4.53))
    arrow(ax, (X, 3.48), (X, 3.03))
    arrow(ax, (X, 2.18), (X, 1.73))

    # 判断分支标签
    arrow(ax, (X + 2.0, 7.8), (X + 2.0, 7.0), color="#C53030", label="否",
          label_pos=(0.12, 0.05))
    arrow(ax, (X, 7.3), (X, 6.95), label="是", label_pos=(0.16, 0))
    # 是否修改数据：否 → 跳过人工确认，直接到执行工具（右侧旁路）
    arrow(ax, (X + 1.9, 5.3), (X + 3.4, 5.3), color="#2F855A", label="否")
    arrow(ax, (X + 3.4, 5.3), (X + 3.4, 2.6), color="#2F855A")
    arrow(ax, (X + 3.4, 2.6), (X + 2.0, 2.6), color="#2F855A")
    # 是 → 人工确认
    arrow(ax, (X, 4.8), (X, 4.53), label="是", label_pos=(0.16, 0))
    # 人工确认：同意 → 执行工具；拒绝/超时 → 右侧旁路到回传结果
    arrow(ax, (X, 3.48), (X, 3.03), label="同意", label_pos=(0.2, 0.05))
    arrow(ax, (X + 2.0, 4.0), (X + 4.6, 4.0), color="#C53030", label="拒绝/超时")
    arrow(ax, (X + 4.6, 4.0), (X + 4.6, 1.3), color="#C53030")
    arrow(ax, (X + 4.6, 1.3), (X + 2.2, 1.3), color="#C53030")

    # 循环回边：从"回传工具结果"左侧回到"调用模型"左侧
    arrow(ax, (X - 2.2, 1.3), (X - 4.4, 1.3), color="#2B6CB0", style="-|>")
    arrow(ax, (X - 4.4, 1.3), (X - 4.4, 9.1), color="#2B6CB0", style="-|>")
    arrow(ax, (X - 4.4, 9.1), (X - 2.3, 9.1), color="#2B6CB0", style="-|>")
    ax.text(X - 3.4, 5.2, "返回继续", rotation=90, fontsize=9, color="#2B6CB0",
            ha="center", va="center")

    # 右侧分支：最终回答 → 结果检查 → 结束
    RX = 9.0
    box(ax, RX, 7.8, 3.4, 0.85, "最终回答", fc="#E9F7EF", ec="#276749")
    box(ax, RX, 6.5, 3.6, 0.85, "④ 结果检查（成功标准）", fc="#E9F7EF", ec="#276749")
    box(ax, RX, 5.3, 2.6, 0.8, "结束", fc="#EDF2F7", ec="#4A5568")
    arrow(ax, (X + 2.0, 7.8), (RX - 1.7, 7.8))
    arrow(ax, (RX, 7.35), (RX, 6.95))
    arrow(ax, (RX, 6.05), (RX, 5.72))

    ax.set_title("图1  Agent 循环与运行时 Harness 控制流程", fontsize=13, pad=18)
    fig.tight_layout()
    out = os.path.join(ART, "loop_diagram.png")
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", out)


def make_harness_diagram():
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 7)
    ax.axis("off")

    box(ax, 6.0, 6.4, 8.4, 0.85, "运行时 Harness（run 入口）", fc="#E8F1FB", ec="#2B6CB0", fs=11, weight="bold")
    # 上层：任务输入 / 上下文 / 日志
    box(ax, 2.0, 5.0, 3.0, 0.9, "任务输入\n(创建临时任务)")
    box(ax, 6.0, 5.0, 3.4, 0.9, "上下文组织\n(system/user/tool 消息)")
    box(ax, 10.0, 5.0, 3.0, 0.9, "日志记录\n(脱敏日志)")
    # 中层：Agent 循环
    box(ax, 6.0, 3.7, 4.2, 0.9, "Agent 循环\n(模型与工具交互)", fc="#E9F7EF", ec="#276749")
    # 下层：工具分发 / 参数权限 / 停止控制 / 结果检查
    box(ax, 2.0, 2.1, 3.0, 0.9, "工具分发\n(白名单)")
    box(ax, 5.0, 2.1, 3.2, 0.9, "参数与权限检查\n(确认·超时)")
    box(ax, 8.2, 2.1, 3.0, 0.9, "停止控制\n(步数·时限·重试)")
    box(ax, 11.2, 2.1, 2.8, 0.9, "结果检查\n(成功标准)")

    # 连接
    arrow(ax, (6.0, 5.95), (2.0, 5.45))
    arrow(ax, (6.0, 5.95), (6.0, 5.45))
    arrow(ax, (6.0, 5.95), (10.0, 5.45))
    arrow(ax, (2.0, 4.55), (5.5, 4.15))
    arrow(ax, (6.0, 4.55), (6.0, 4.15))
    arrow(ax, (10.0, 4.55), (6.5, 4.15))
    arrow(ax, (3.5, 3.7), (2.0, 2.55))
    arrow(ax, (5.5, 3.7), (5.0, 2.55))
    arrow(ax, (6.6, 3.7), (8.2, 2.55))
    arrow(ax, (8.0, 3.7), (11.2, 2.55))

    # 模型与工具（外部参与）
    box(ax, 6.0, 0.6, 4.6, 0.8, "模型（deepseek-chat / Mock）", fc="#FDF7E6", ec="#B7791F")
    box(ax, 1.6, 0.6, 4.6, 0.8, "工具（detect / summary / redact）", fc="#FDF7E6", ec="#B7791F")
    arrow(ax, (5.5, 3.7), (6.0, 1.0), style="-|>")
    arrow(ax, (2.0, 2.1 - 0.45), (1.6, 1.0), style="-|>")

    ax.set_title("图2  运行时 Harness 模块职责", fontsize=13, pad=14)
    fig.tight_layout()
    out = os.path.join(ART, "harness_diagram.png")
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", out)


if __name__ == "__main__":
    make_loop_diagram()
    make_harness_diagram()
    print("DONE")
