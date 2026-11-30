"""脱敏日志：记录运行过程，遮蔽敏感值与密钥。"""
from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime

from ..detectors.rule_detector import _EMAIL_RE, _ID_RE, _PHONE_RE

_ENTITY_PATTERNS = [
    (_PHONE_RE, "[手机号]"),
    (_EMAIL_RE, "[邮箱]"),
    (_ID_RE, "[身份证号]"),
]
_KEY_RE = re.compile(r"(sk-[A-Za-z0-9_-]{6,}|[A-Za-z0-9_-]{20,})")


def mask_sensitive(text: str) -> str:
    """把手机号、邮箱、身份证号及疑似密钥替换为占位标签。"""
    t = text
    for pattern, label in _ENTITY_PATTERNS:
        t = pattern.sub(label, t)
    t = _KEY_RE.sub("[密钥]", t)
    return t


class RunLogger:
    """追加写 JSON 行日志，写入前统一脱敏。"""

    def __init__(self, run_dir: str = "logs") -> None:
        os.makedirs(run_dir, exist_ok=True)
        self.path = os.path.join(run_dir, "agent.log")
        self._lock = threading.Lock()

    def log(self, level: str, event: str, **fields) -> str:
        record = {
            "ts": datetime.now().isoformat(timespec="milliseconds"),
            "level": level,
            "event": event,
            **fields,
        }
        line = mask_sensitive(json.dumps(record, ensure_ascii=False, default=str))
        with self._lock:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        return line
