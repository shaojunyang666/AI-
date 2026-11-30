"""实验8 端到端测试：覆盖正常流程、非法输入、状态冲突、取消、降级与数据隔离。

全部使用规则模式（use_semantic=False），不依赖本地模型是否启动，
保证测试可重复；语义链路由实验7 的评测脚本单独覆盖。
"""
from __future__ import annotations

import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import web.app as webapp  # noqa: E402

client = TestClient(webapp.app)

TEXT = "联系人张伟，手机号 13800138000，邮箱 zhang@example.com，身份证号 11010519491231002X。"


def new_task(text: str = TEXT) -> str:
    r = client.post("/api/tasks", json={"text": text})
    assert r.status_code == 200, r.text
    return r.json()["task_id"]


def detect(task_id: str, semantic: bool = False) -> dict:
    r = client.post(f"/api/tasks/{task_id}/detect", json={"use_semantic": semantic})
    assert r.status_code == 200, r.text
    return r.json()


def confirm_all(task_id: str, data: dict) -> None:
    for e in data["entities"]:
        r = client.patch(f"/api/tasks/{task_id}/entities/{e['id']}", json={"status": "confirmed"})
        assert r.status_code == 200


def test_e2e_01_normal_flow() -> None:
    """正常流程：创建 -> 检测 -> 全部确认 -> 导出。"""
    tid = new_task()
    data = detect(tid)
    assert data["status"] == "review_required"
    assert len(data["entities"]) == 3
    confirm_all(tid, data)
    r = client.post(f"/api/tasks/{tid}/export", json={"filename": "结果"})
    assert r.status_code == 200
    body = r.json()
    assert body["replacement_count"] == 3
    assert "13800138000" not in body["export_text"]
    assert "[手机号 1]" in body["export_text"]


def test_e2e_02_empty_input_rejected() -> None:
    r = client.post("/api/tasks", json={"text": "   "})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INVALID_INPUT"


def test_e2e_03_text_too_long() -> None:
    r = client.post("/api/tasks", json={"text": "字" * 50001})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "TEXT_TOO_LONG"


def test_e2e_04_export_before_review_rejected() -> None:
    tid = new_task()
    detect(tid)
    r = client.post(f"/api/tasks/{tid}/export", json={})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "REVIEW_INCOMPLETE"


def test_e2e_05_cancel_then_detect_rejected() -> None:
    tid = new_task()
    assert client.post(f"/api/tasks/{tid}/cancel").status_code == 200
    r = client.post(f"/api/tasks/{tid}/detect", json={"use_semantic": False})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "TASK_CANCELLED"


def test_e2e_06_ignore_entity_keeps_original() -> None:
    tid = new_task()
    data = detect(tid)
    phone = next(e for e in data["entities"] if e["type"] == "PHONE")
    client.patch(f"/api/tasks/{tid}/entities/{phone['id']}", json={"status": "ignored"})
    for e in data["entities"]:
        if e["id"] != phone["id"]:
            client.patch(f"/api/tasks/{tid}/entities/{e['id']}", json={"status": "confirmed"})
    body = client.post(f"/api/tasks/{tid}/export", json={}).json()
    assert "13800138000" in body["export_text"]
    assert body["ignored_count"] == 1


def test_e2e_07_model_down_falls_back_to_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(webapp, "AI_FORCE_DOWN", True)
    tid = new_task()
    data = detect(tid, semantic=True)
    assert data["mode"] == "rules_only"
    assert data["warnings"], "降级时必须给出提示"
    assert any("不可用" in w for w in data["warnings"])


def test_e2e_08_two_tasks_do_not_mix() -> None:
    t1 = new_task("甲的邮箱 a@test.com。")
    t2 = new_task("乙的手机号 13900139000。")
    d1 = detect(t1)
    d2 = detect(t2)
    assert d1["text"].startswith("甲")
    assert d2["text"].startswith("乙")
    assert {e["type"] for e in d1["entities"]} == {"EMAIL"}
    assert {e["type"] for e in d2["entities"]} == {"PHONE"}


def test_e2e_09_unknown_task_returns_404() -> None:
    r = client.get("/api/tasks/not-exist")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "TASK_NOT_FOUND"


def test_e2e_10_refresh_restores_task() -> None:
    tid = new_task()
    detect(tid)
    r = client.get(f"/api/tasks/{tid}")
    assert r.status_code == 200
    assert r.json()["status"] == "review_required"
    assert r.json()["pending_count"] == 3
