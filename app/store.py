"""进程内任务存储：临时保存任务正文、候选与脱敏结果，不持久化。

原始正文与候选只存在于内存中，任务删除或服务重启后即被清除。
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass
class RedactionTask:
    id: str
    text: str
    status: str = "created"           # created -> detected -> redacted
    entities: list = field(default_factory=list)      # 候选字典列表（不含原文值）
    applied_entity_ids: list = field(default_factory=list)  # 已脱敏的候选，保证幂等
    redacted_text: str | None = None
    created_at: float = field(default_factory=time.time)


class TaskStore:
    """线程安全的进程内字典存储。"""

    def __init__(self) -> None:
        self._tasks: dict[str, RedactionTask] = {}

    def create(self, text: str) -> RedactionTask:
        task_id = uuid.uuid4().hex[:12]
        task = RedactionTask(id=task_id, text=text)
        self._tasks[task_id] = task
        return task

    def get(self, task_id: str) -> RedactionTask | None:
        return self._tasks.get(task_id)

    def delete(self, task_id: str) -> bool:
        return self._tasks.pop(task_id, None) is not None
