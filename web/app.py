"""实验8 集成版本：本地 Web 应用。

把实验4的任务流程（输入 -> 检测 -> 复核 -> 预览 -> 导出）与实验7的
核心 AI 能力（本地大模型语义识别）接入同一个任务对象和同一套接口。

启动：
    python -m uvicorn web.app:app --host 127.0.0.1 --port 8010
"""
from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass, field

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app.ai.pipeline import run_pipeline
from app.ai.semantic_detector import LocalSemanticDetector
from app.redaction.redactor import redact

BASE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(BASE, "static")
EXPORTS = os.path.join(os.path.dirname(BASE), "exports")
os.makedirs(EXPORTS, exist_ok=True)

MAX_CHARS = 50_000

app = FastAPI(title="AI 对话与文档隐私脱敏助手", version="1.0")

# 允许在演示/测试时注入“模型服务不可用”，用于验证降级路径
AI_FORCE_DOWN = os.getenv("AI_FORCE_DOWN", "0") == "1"


@dataclass
class Task:
    id: str
    text: str
    status: str = "created"          # created/detecting/review_required/exported/failed/cancelled
    mode: str = ""
    entities: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    generation: int = 0
    duration_ms: float = 0.0
    export_text: str = ""
    export_file: str = ""

    def summary(self) -> dict:
        return {
            "task_id": self.id,
            "status": self.status,
            "mode": self.mode,
            "char_count": len(self.text),
            "entity_count": len(self.entities),
            "pending_count": sum(1 for e in self.entities if e["status"] == "pending"),
            "warnings": self.warnings,
            "duration_ms": round(self.duration_ms, 1),
            "updated_at": self.updated_at,
        }

    def detail(self) -> dict:
        data = self.summary()
        data["text"] = self.text
        data["entities"] = self.entities
        data["export_text"] = self.export_text
        data["export_file"] = os.path.basename(self.export_file) if self.export_file else ""
        return data


TASKS: dict[str, Task] = {}


class CreateIn(BaseModel):
    text: str = Field(default="")


class DetectIn(BaseModel):
    use_semantic: bool = True


class EntityPatch(BaseModel):
    status: str | None = None
    type: str | None = None


class ExportIn(BaseModel):
    filename: str = ""


VALID_ENTITY_TYPES = {"PERSON", "PHONE", "EMAIL", "ID_CARD", "ADDRESS"}


def get_task(task_id: str) -> Task:
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "任务不存在或已清理。"})
    return task


@app.get("/")
def index() -> FileResponse:
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "ai_forced_down": AI_FORCE_DOWN, "model": "qwen2.5:1.5b"}


@app.post("/api/tasks")
def create_task(payload: CreateIn) -> dict:
    text = (payload.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail={"code": "INVALID_INPUT", "message": "请先输入或粘贴需要检测的文本。"})
    if len(text) > MAX_CHARS:
        raise HTTPException(
            status_code=400,
            detail={"code": "TEXT_TOO_LONG", "message": f"文本超过 {MAX_CHARS} 字上限，请拆分后再试。"},
        )
    task = Task(id=uuid.uuid4().hex[:8], text=text)
    TASKS[task.id] = task
    return {"task_id": task.id, "status": task.status, "char_count": len(text)}


@app.post("/api/tasks/{task_id}/detect")
def detect(task_id: str, payload: DetectIn) -> dict:
    task = get_task(task_id)
    if task.status in ("detecting",):
        raise HTTPException(status_code=409, detail={"code": "TASK_BUSY", "message": "该任务正在检测中，请等待结果。"})
    if task.status in ("cancelled",):
        raise HTTPException(status_code=409, detail={"code": "TASK_CANCELLED", "message": "任务已取消，请重新创建任务。"})

    task.status = "detecting"
    task.updated_at = time.time()
    task.generation += 1
    generation = task.generation
    started = time.perf_counter()

    use_semantic = payload.use_semantic and not AI_FORCE_DOWN
    detector = LocalSemanticDetector()
    result = run_pipeline(task.text, use_semantic=use_semantic, detector=detector)

    if AI_FORCE_DOWN:
        result.mode = "rules_only"
        result.warnings.append("语义模型服务当前不可用，已切换到规则模式，姓名和地址可能遗漏，请人工检查。")

    # 迟到的结果：任务在检测期间被取消，丢弃本次结果
    if task.generation != generation or task.status == "cancelled":
        return {"task_id": task.id, "status": "cancelled", "discarded": True, "entities": []}

    task.entities = [
        {
            "id": f"e{i + 1}",
            "type": e["type"],
            "start": e["start"],
            "end": e["end"],
            "confidence": e["confidence"],
            "source": e["source"],
            "status": "pending",
            "text": task.text[e["start"]:e["end"]],
        }
        for i, e in enumerate(result.entities)
    ]
    task.mode = result.mode
    task.warnings = result.warnings
    task.duration_ms = (time.perf_counter() - started) * 1000
    task.status = "review_required"
    task.updated_at = time.time()
    return task.detail()


@app.patch("/api/tasks/{task_id}/entities/{entity_id}")
def patch_entity(task_id: str, entity_id: str, payload: EntityPatch) -> dict:
    task = get_task(task_id)
    if task.status != "review_required":
        raise HTTPException(status_code=409, detail={"code": "TASK_STATE_INVALID", "message": "当前任务不在复核状态。"})
    for e in task.entities:
        if e["id"] == entity_id:
            if payload.status in ("pending", "confirmed", "ignored"):
                e["status"] = payload.status
            if payload.type:
                if payload.type not in VALID_ENTITY_TYPES:
                    raise HTTPException(status_code=400,
                                        detail={"code": "INVALID_ENTITY_TYPE", "message": "候选类型不在允许范围内。"})
                e["type"] = payload.type
            task.updated_at = time.time()
            return task.detail()
    raise HTTPException(status_code=404, detail={"code": "ENTITY_NOT_FOUND", "message": "候选项不存在。"})


@app.post("/api/tasks/{task_id}/export")
def export(task_id: str, payload: ExportIn) -> dict:
    task = get_task(task_id)
    if task.status == "cancelled":
        raise HTTPException(status_code=409, detail={"code": "TASK_CANCELLED", "message": "任务已取消，无法导出。"})
    if task.status != "review_required":
        raise HTTPException(status_code=409, detail={"code": "TASK_STATE_INVALID", "message": "请先完成检测。"})
    if any(e["status"] == "pending" for e in task.entities):
        raise HTTPException(
            status_code=409,
            detail={"code": "REVIEW_INCOMPLETE", "message": "还有候选项未确认，请逐项确认或忽略后再导出。"},
        )

    confirmed = [e for e in task.entities if e["status"] == "confirmed"]
    text, counts = redact(task.text, confirmed)
    task.export_text = text
    task.status = "exported"
    task.updated_at = time.time()

    name = (payload.filename or "脱敏结果").strip() or "脱敏结果"
    safe = "".join(ch for ch in name if ch not in '\\/:*?"<>|')[:40]
    path = os.path.join(EXPORTS, f"{safe}_{task.id}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    task.export_file = path

    return {
        "task_id": task.id,
        "status": task.status,
        "export_text": text,
        "replacement_count": sum(counts.values()),
        "counts": counts,
        "file": os.path.basename(path),
        "ignored_count": sum(1 for e in task.entities if e["status"] == "ignored"),
    }


@app.post("/api/tasks/{task_id}/cancel")
def cancel(task_id: str) -> dict:
    task = get_task(task_id)
    if task.status in ("exported",):
        raise HTTPException(status_code=409, detail={"code": "TASK_STATE_INVALID", "message": "任务已导出，不能取消。"})
    task.status = "cancelled"
    task.generation += 1
    task.updated_at = time.time()
    return task.summary()


@app.get("/api/tasks/{task_id}")
def get_task_detail(task_id: str) -> dict:
    return get_task(task_id).detail()


@app.exception_handler(HTTPException)
def http_error_handler(request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, dict) else {"code": "ERROR", "message": str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": detail})
