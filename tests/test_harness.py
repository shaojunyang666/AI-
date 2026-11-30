"""Harness 测试：成功标准检查、人工确认（同意/拒绝）、日志脱敏。"""
from __future__ import annotations

import os

from app.agent.harness import Harness
from app.agent.llm import PolicyMockLLM
from app.agent.logger import mask_sensitive

SAMPLE = (
    "联系人张伟，手机号13800138000，邮箱zhang@example.com，"
    "身份证号11010519491231002X。张伟稍后会再次联系。"
)


def test_normal_completion_success(tmp_path):
    h = Harness(llm=PolicyMockLLM(), confirm_handler=lambda s, t: True,
                run_dir=str(tmp_path))
    r = h.run(SAMPLE, "检测并脱敏手机号、邮箱、身份证号")
    assert r["status"] == "success"
    assert r["success_check"] is True
    assert r["redacted_text"]
    assert "13800138000" not in r["redacted_text"]
    assert "zhang@example.com" not in r["redacted_text"]
    assert "11010519491231002X" not in r["redacted_text"]


def test_confirm_reject(tmp_path):
    h = Harness(llm=PolicyMockLLM(), confirm_handler=lambda s, t: False,
                run_dir=str(tmp_path))
    r = h.run(SAMPLE, "检测并脱敏手机号、邮箱、身份证号")
    assert r["success_check"] is False
    assert r["redacted_text"] is None
    codes = [tc["error_code"] for tc in r["tool_calls"]]
    assert "CONFIRMATION_REJECTED" in codes


def test_confirm_accept(tmp_path):
    h = Harness(llm=PolicyMockLLM(), confirm_handler=lambda s, t: True,
                run_dir=str(tmp_path))
    r = h.run(SAMPLE, "检测并脱敏手机号、邮箱、身份证号")
    assert r["success_check"] is True
    codes = [tc["error_code"] for tc in r["tool_calls"]]
    assert all(c is None for c in codes)


def test_logging_masks_sensitive(tmp_path):
    h = Harness(llm=PolicyMockLLM(), confirm_handler=lambda s, t: True,
                run_dir=str(tmp_path))
    h.run(SAMPLE, "检测并脱敏手机号、邮箱、身份证号")
    with open(os.path.join(str(tmp_path), "agent.log"), encoding="utf-8") as f:
        content = f.read()
    assert "13800138000" not in content
    assert "zhang@example.com" not in content
    assert "11010519491231002X" not in content


def test_mask_sensitive_function():
    assert "13800138000" not in mask_sensitive("电话 13800138000 联系")
    assert "zhang@example.com" not in mask_sensitive("邮箱 zhang@example.com 可用")
    assert "[手机号]" in mask_sensitive("电话 13800138000 联系")
