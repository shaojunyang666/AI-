"""实验7 原型流水线（初版）：规则检测 + 本地模型语义检测，只做重叠去重。"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.detectors.rule_detector import RuleDetector
from app.ai.semantic_detector import LocalSemanticDetector, SemanticResult


@dataclass
class PipelineResult:
    entities: list[dict] = field(default_factory=list)
    mode: str = "rules_and_local_llm"
    warnings: list[str] = field(default_factory=list)
    latency_ms: dict = field(default_factory=dict)
    semantic_status: str = "n/a"


def merge(text: str, rule_entities: list, llm_entities: list) -> tuple[list[dict], list[str]]:
    merged: list[dict] = []
    for e in rule_entities:
        merged.append({"type": e.type, "start": e.start, "end": e.end,
                       "confidence": e.confidence, "source": "rule"})
    for e in llm_entities:
        if any(e.start < m["end"] and e.end > m["start"] for m in merged):
            continue
        merged.append({"type": e.type, "start": e.start, "end": e.end,
                       "confidence": e.confidence, "source": "local_llm"})
    merged.sort(key=lambda x: (x["start"], x["end"]))
    return merged, []


def run_pipeline(text: str, use_semantic: bool = True, detector: LocalSemanticDetector | None = None) -> PipelineResult:
    rule = RuleDetector().detect(text)
    warnings: list[str] = []
    latency: dict = {}
    result = PipelineResult()

    llm_entities: list = []
    if use_semantic:
        det = detector or LocalSemanticDetector()
        sem: SemanticResult = det.detect(text)
        latency["semantic_ms"] = round(sem.latency_ms, 1)
        result.semantic_status = sem.status
        if sem.status != "ok":
            warnings.append(f"语义模型不可用（{sem.status}）：{sem.detail}，已降级为规则模式")
            result.mode = "rules_only"
        else:
            llm_entities = sem.entities
    else:
        result.mode = "rules_only"

    result.entities, notes = merge(text, rule, llm_entities)
    warnings.extend(notes)
    result.warnings = warnings
    result.latency_ms = latency
    return result
