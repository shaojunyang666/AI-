"""实验10 与安全改动相关的快速单元测试（不依赖本地模型）。"""
from fastapi.testclient import TestClient

import web.app as webapp
from app.ai.pipeline import _mask_for_model, run_pipeline
from app.ai.semantic_detector import SemanticEntity, SemanticResult
from app.detectors.rule_detector import RuleDetector

client = TestClient(webapp.app)


def test_mask_for_model_hides_format_fields() -> None:
    text = "张伟 13800138000 zhang@example.com 11010519491231002X。"
    masked = _mask_for_model(text, RuleDetector().detect(text))
    for raw in ("13800138000", "zhang@example.com", "11010519491231002X"):
        assert raw not in masked
    assert len(masked) == len(text)
    assert "张伟" in masked


def test_out_of_range_model_span_dropped() -> None:
    class BadDetector:
        prompt_version = "v3"

        def detect(self, text):
            return SemanticResult(entities=[SemanticEntity("PERSON", 0, 999, 0.9)], status="ok")

    res = run_pipeline("联系人张伟。", use_semantic=True, detector=BadDetector())
    assert res.entities == []
    assert any("越界" in w for w in res.warnings)


def test_invalid_entity_type_is_rejected() -> None:
    r = client.post("/api/tasks", json={"text": "联系人张伟，手机号 13800138000。"})
    tid = r.json()["task_id"]
    client.post(f"/api/tasks/{tid}/detect", json={"use_semantic": False})
    r = client.patch(f"/api/tasks/{tid}/entities/e1", json={"type": "EVIL"})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "INVALID_ENTITY_TYPE"
