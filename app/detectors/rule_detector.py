"""规则检测器：识别手机号、邮箱、身份证号等格式明确的信息。

只读、无副作用。检测结果只返回类型与字符跨度，不含原文敏感值；
原始值始终只存在于任务正文中，由调用方按跨度读取。
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# 身份证号校验位权重与校验码表
_ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
_ID_CHECK_CODES = "10X98765432"

# 手机号：11 位，1 开头，第二位 3-9（覆盖 13x/15x/18x 等常见号段）
_PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
# 邮箱：简化正则
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 身份证号：17 位数字 + 1 位数字或 X/x
_ID_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
# 前面是编号类词的 11 位数字（如“课程编号 13800138000”）不是手机号
_IDENTIFIER_BEFORE = re.compile(r"(?:课程编号|订单编号|订单号|工号|学号|员工编号|编号)\s*$")


def _is_identifier_number(text: str, position: int) -> bool:
    prefix = text[max(0, position - 12):position]
    return bool(_IDENTIFIER_BEFORE.search(prefix))


def _is_valid_id_card(number: str) -> bool:
    """校验 18 位身份证号的校验位。"""
    if len(number) != 18:
        return False
    total = 0
    for i in range(17):
        ch = number[i]
        if not ch.isdigit():
            return False
        total += int(ch) * _ID_WEIGHTS[i]
    check = _ID_CHECK_CODES[total % 11]
    return number[-1].upper() == check


@dataclass
class Candidate:
    """候选项：类型 + 字符跨度，不携带原文值。"""

    type: str          # PHONE / EMAIL / ID_CARD
    start: int         # 起始字符位置（含）
    end: int           # 结束字符位置（不含）
    confidence: float  # 0..1
    source: str        # rule

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
            "source": self.source,
        }


class RuleDetector:
    """规则检测器，支持 PHONE、EMAIL、ID_CARD 三类。"""

    SUPPORTED_TYPES = ("PHONE", "EMAIL", "ID_CARD")

    def detect(self, text: str, entity_types: list[str] | None = None) -> list[Candidate]:
        types = set(entity_types) if entity_types else set(self.SUPPORTED_TYPES)
        results: list[Candidate] = []

        if "PHONE" in types:
            for m in _PHONE_RE.finditer(text):
                if _is_identifier_number(text, m.start()):
                    continue
                results.append(Candidate("PHONE", m.start(), m.end(), 0.99, "rule"))

        if "EMAIL" in types:
            for m in _EMAIL_RE.finditer(text):
                results.append(Candidate("EMAIL", m.start(), m.end(), 0.99, "rule"))

        if "ID_CARD" in types:
            for m in _ID_RE.finditer(text):
                if _is_valid_id_card(m.group()):
                    results.append(Candidate("ID_CARD", m.start(), m.end(), 0.99, "rule"))

        results.sort(key=lambda c: (c.start, c.end))
        return results
