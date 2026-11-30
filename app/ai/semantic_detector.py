"""实验7 核心 AI 能力原型：本地大模型语义实体识别。

只做一件事：从中文文本中找出“姓名”和“地址”两类依赖上下文的候选片段，
输出字符跨度和置信度，供规则检测结果合并使用。

设计约束（沿用实验3 ADR-004、实验5 隐私边界）：
- 模型运行在本机 Ollama，不把文本发送到云端；
- 模型只返回原文片段与类型，不返回偏移量，偏移由程序在原文中定位，找不到即丢弃；
- 程序对结果做跨度校验、去重和与规则结果的重叠处理，不信任模型自报的准确性。
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DEFAULT_CONFIG = {
    "provider": "ollama-openai-compatible",
    "base_url": "http://127.0.0.1:11434/v1",
    "api_key": "ollama",
    "model": "qwen2.5:1.5b",
    "temperature": 0.0,
    "top_p": 0.9,
    "max_tokens": 512,
    "timeout_seconds": 60,
    "prompt_version": "v2",
}


@dataclass
class SemanticEntity:
    type: str
    start: int
    end: int
    confidence: float
    source: str = "local_llm"

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
            "source": self.source,
        }


@dataclass
class SemanticResult:
    entities: list[SemanticEntity] = field(default_factory=list)
    status: str = "ok"          # ok / unavailable / invalid_output / timeout
    detail: str = ""
    latency_ms: float = 0.0
    prompt_version: str = "v2"
    raw_output: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "detail": self.detail,
            "latency_ms": round(self.latency_ms, 1),
            "prompt_version": self.prompt_version,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "entities": [e.to_dict() for e in self.entities],
        }


def load_config(path: str | None = None) -> dict:
    cfg = dict(DEFAULT_CONFIG)
    path = path or os.path.join(BASE_DIR, "config.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def load_prompt(version: str) -> str:
    path = os.path.join(BASE_DIR, "prompts", f"semantic_{version}.txt")
    with open(path, encoding="utf-8") as f:
        return f.read()


class LocalSemanticDetector:
    """调用本地模型识别姓名与地址，返回可校验的字符跨度。"""

    SUPPORTED_TYPES = ("PERSON", "ADDRESS")

    def __init__(self, config: dict | None = None) -> None:
        self.cfg = config or load_config()
        self.prompt_version = self.cfg.get("prompt_version", "v2")
        self.prompt = load_prompt(self.prompt_version)

    # ------------------------------------------------------------------
    def _client(self):
        from openai import OpenAI

        return OpenAI(
            api_key=self.cfg["api_key"],
            base_url=self.cfg["base_url"],
            timeout=self.cfg["timeout_seconds"],
        )

    def detect(self, text: str) -> SemanticResult:
        started = time.perf_counter()
        try:
            client = self._client()
            resp = client.chat.completions.create(
                model=self.cfg["model"],
                messages=[
                    {"role": "system", "content": self.prompt},
                    {"role": "user", "content": text},
                ],
                temperature=self.cfg["temperature"],
                top_p=self.cfg["top_p"],
                max_tokens=self.cfg["max_tokens"],
                response_format={"type": "json_object"},
            )
            raw = (resp.choices[0].message.content or "").strip()
            usage = getattr(resp, "usage", None)
            pt = int(getattr(usage, "prompt_tokens", 0) or 0)
            ct = int(getattr(usage, "completion_tokens", 0) or 0)
        except Exception as exc:  # 连接失败、超时、服务未启动等
            kind = type(exc).__name__
            status = "timeout" if "Timeout" in kind or "timeout" in str(exc).lower() else "unavailable"
            return SemanticResult(
                status=status,
                detail=f"{kind}: {exc}"[:200],
                latency_ms=(time.perf_counter() - started) * 1000,
                prompt_version=self.prompt_version,
            )

        latency = (time.perf_counter() - started) * 1000
        entities, error = self._parse_and_validate(raw, text)
        if error:
            return SemanticResult(
                status="invalid_output",
                detail=error,
                latency_ms=latency,
                prompt_version=self.prompt_version,
                raw_output=raw,
            )
        return SemanticResult(
            entities=entities,
            latency_ms=latency,
            prompt_version=self.prompt_version,
            raw_output=raw,
            prompt_tokens=pt,
            completion_tokens=ct,
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _loads_with_repair(raw: str) -> tuple[Any, bool]:
        """解析模型输出；容忍代码块包裹与末尾被截断的情况。

        小参数模型在长文本上容易把 JSON 写超长度，程序按“最后一个完整对象”
        截断后补齐括号再解析，能救回一部分结果；救不回时返回 None 交由上层降级。
        """
        s = raw.strip()
        if s.startswith("```"):
            s = s.strip("`")
            s = s[s.find("{"):] if "{" in s else s
        try:
            return json.loads(s), False
        except json.JSONDecodeError:
            pass

        start = s.find("{")
        if start < 0:
            return None, False
        body = s[start:]
        # 从后往前找可闭合的位置，逐步补齐括号
        for cut in range(len(body), 0, -1):
            chunk = body[:cut].rstrip().rstrip(",")
            for suffix in ("]}", "]}}", "}]}", "}"):
                try:
                    return json.loads(chunk + suffix), True
                except json.JSONDecodeError:
                    continue
        return None, False

    def _parse_and_validate(self, raw: str, text: str) -> tuple[list[SemanticEntity], str]:
        data, repaired = self._loads_with_repair(raw)
        if data is None:
            return [], "返回内容不是合法 JSON"

        items: Any
        if isinstance(data, dict):
            items = data.get("entities")
        else:
            items = data
        if not isinstance(items, list):
            return [], "缺少 entities 数组"

        found: list[SemanticEntity] = []
        used: list[tuple[int, int]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            etype = str(item.get("type", "")).upper()
            value = item.get("text")
            if etype not in self.SUPPORTED_TYPES or not isinstance(value, str) or not value:
                continue
            # 模型只给片段，偏移由程序在原文中定位；找不到即视为无效输出
            start = text.find(value)
            if start < 0:
                continue
            end = start + len(value)
            if any(start < e and end > s for s, e in used):
                continue  # 与已接受片段重叠
            used.append((start, end))
            try:
                conf = float(item.get("confidence", 0.6))
            except (TypeError, ValueError):
                conf = 0.6
            conf = max(0.3, min(0.99, conf))
            found.append(SemanticEntity(etype, start, end, conf))
        found.sort(key=lambda e: (e.start, e.end))
        return found, ""
