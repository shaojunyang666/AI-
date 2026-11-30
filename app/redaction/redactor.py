"""脱敏引擎：对已确认候选项执行一致占位符替换。

同一类型使用一致占位符（如 [手机号 1]、[手机号 2]），
按出现顺序编号，并从后向前替换以避免字符偏移。
"""
from __future__ import annotations

from collections import defaultdict

TYPE_LABEL = {
    "PHONE": "手机号",
    "EMAIL": "邮箱",
    "ID_CARD": "身份证号",
    "NAME": "姓名",
    "PERSON": "姓名",
    "ADDRESS": "地址",
}


def redact(text: str, entities: list) -> tuple[str, dict[str, int]]:
    """对给定候选项（含 type/start/end）执行一致占位符替换。

    返回 (脱敏文本, {类型: 替换数量})。
    """
    ordered = sorted(entities, key=lambda e: (e.get("start", 0), e.get("end", 0)))
    sequence: dict[str, int] = defaultdict(int)
    replacements: list[tuple[int, int, str]] = []
    counts: dict[str, int] = defaultdict(int)

    for e in ordered:
        etype = e["type"]
        sequence[etype] += 1
        label = TYPE_LABEL.get(etype, etype)
        placeholder = f"[{label} {sequence[etype]}]"
        replacements.append((e["start"], e["end"], placeholder))
        counts[etype] += 1

    result = text
    # 从后向前替换，保证前面的位置不受后面长度变化影响
    for start, end, placeholder in sorted(replacements, key=lambda x: x[0], reverse=True):
        result = result[:start] + placeholder + result[end:]

    return result, dict(counts)
