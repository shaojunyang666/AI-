"""实验7 原型流水线：规则检测 + 本地模型语义检测 + 程序侧结果校验。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.detectors.rule_detector import RuleDetector
from app.ai.semantic_detector import LocalSemanticDetector, SemanticEntity, SemanticResult

# 单独的称谓、代词不构成姓名
PERSON_STOPWORDS = {"老师", "经理", "先生", "女士", "同学", "医生", "他", "她", "它", "本人", "对方"}
# 地址必须出现门牌、楼栋或道路等可定位信息，避免把机构名、普通地名当作地址
ADDRESS_CUE = re.compile(r"[0-9０-９]|号|室|楼|栋|单元|小区|街|路|巷|村|镇")


@dataclass
class PipelineResult:
    entities: list[dict] = field(default_factory=list)
    mode: str = "rules_and_local_llm"
    warnings: list[str] = field(default_factory=list)
    latency_ms: dict = field(default_factory=dict)
    semantic_status: str = "n/a"


def _accept(entity_type: str, text: str) -> bool:
    """程序侧校验：不信任模型给出的类型，按项目规则再筛一遍。"""
    if entity_type == "PERSON":
        return len(text) >= 2 and text not in PERSON_STOPWORDS and bool(re.search(r"[\u4e00-\u9fa5A-Za-z]", text))
    if entity_type == "ADDRESS":
        return len(text) >= 5 and bool(ADDRESS_CUE.search(text))
    return True


def _expand_occurrences(text: str, entity: dict, taken: list[tuple[int, int]]) -> list[dict]:
    """同一实体在文中多次出现时补齐全部跨度，保证替换一致。"""
    value = text[entity["start"]:entity["end"]]
    if not value:
        return [entity]
    spans = []
    start = 0
    while True:
        pos = text.find(value, start)
        if pos < 0:
            break
        end = pos + len(value)
        if not any(pos < t_end and end > t_start for t_start, t_end in taken):
            spans.append({**entity, "start": pos, "end": end})
            taken.append((pos, end))
        start = pos + len(value)
    return spans or [entity]


def merge(text: str, rule_entities: list, llm_entities: list) -> tuple[list[dict], list[str]]:
    """规则结果优先；模型结果先经过程序校验，再与规则结果合并。"""
    merged: list[dict] = []
    notes: list[str] = []
    taken: list[tuple[int, int]] = []

    for e in rule_entities:
        merged.append({"type": e.type, "start": e.start, "end": e.end,
                       "confidence": e.confidence, "source": "rule"})
        taken.append((e.start, e.end))

    for e in llm_entities:
        if not (0 <= e.start < e.end <= len(text)):
            notes.append(f"候选 {e.type} 跨度越界，已丢弃")
            continue
        value = text[e.start:e.end]
        if any(e.start < t_end and e.end > t_start for t_start, t_end in taken):
            continue
        if not _accept(e.type, value):
            notes.append(f"候选 {e.type}「{value}」未通过程序校验，已丢弃")
            continue
        base = {"type": e.type, "start": e.start, "end": e.end,
                "confidence": e.confidence, "source": "local_llm"}
        for span in _expand_occurrences(text, base, taken):
            merged.append(span)

    merged.sort(key=lambda x: (x["start"], x["end"]))
    return merged, notes


def _simple_merge(text: str, rule_entities: list, llm_entities: list) -> tuple[list[dict], list[str]]:
    """初版做法：只做重叠去重，不做程序侧校验和重复实体补齐。"""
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


def _split_chunks(text: str) -> list[tuple[int, str]]:
    """按句号/分号/问号/叹号/换行切分；保留偏移量，单片不切。"""
    chunks = []
    for match in re.finditer(r"[^。！？；\n]+[。！？；\n]?", text):
        value = match.group()
        if value.strip():
            chunks.append((match.start(), value))
    return chunks


def _detect_chunks(detector: LocalSemanticDetector, text: str) -> SemanticResult:
    """文本含多个句子时逐句调用模型，合并结果并还原原始偏移。"""
    chunks = _split_chunks(text)
    if len(chunks) <= 1:
        return detector.detect(text)

    entities: list[SemanticEntity] = []
    total_ms = 0.0
    prompt_tokens = 0
    completion_tokens = 0
    for offset, chunk in chunks:
        part = detector.detect(chunk)
        total_ms += part.latency_ms
        prompt_tokens += part.prompt_tokens
        completion_tokens += part.completion_tokens
        if part.status != "ok":
            return SemanticResult(
                status=part.status,
                detail=f"分块 {offset}: {part.detail}",
                latency_ms=total_ms,
                prompt_version=detector.prompt_version,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
        for e in part.entities:
            entities.append(SemanticEntity(e.type, e.start + offset, e.end + offset, e.confidence, e.source))
    return SemanticResult(
        entities=entities,
        status="ok",
        latency_ms=total_ms,
        prompt_version=detector.prompt_version,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )


def _mask_for_model(text: str, rule_entities: list) -> str:
    """送模型前把规则已识别的手机号、邮箱、身份证号替换成等长 X，偏移不变。"""
    chars = list(text)
    for e in rule_entities:
        if e.type in ("PHONE", "EMAIL", "ID_CARD"):
            for i in range(e.start, e.end):
                chars[i] = "X"
    return "".join(chars)


def run_pipeline(text: str, use_semantic: bool = True,
                 detector: LocalSemanticDetector | None = None,
                 postprocess: bool = True) -> PipelineResult:
    rule = RuleDetector().detect(text)
    warnings: list[str] = []
    latency: dict = {}
    result = PipelineResult()

    llm_entities: list = []
    if use_semantic:
        det = detector or LocalSemanticDetector()
        sem: SemanticResult = _detect_chunks(det, _mask_for_model(text, rule))
        latency["semantic_ms"] = round(sem.latency_ms, 1)
        latency["prompt_tokens"] = sem.prompt_tokens
        latency["completion_tokens"] = sem.completion_tokens
        result.semantic_status = sem.status
        if sem.status != "ok":
            warnings.append(f"语义模型不可用（{sem.status}）：{sem.detail}，已降级为规则模式")
            result.mode = "rules_only"
        else:
            llm_entities = sem.entities
            for e in sem.entities:
                if e.confidence < 0.6:
                    warnings.append(f"低置信度候选（{e.type}），需人工确认")
    else:
        result.mode = "rules_only"

    if postprocess:
        result.entities, notes = merge(text, rule, llm_entities)
    else:
        result.entities, notes = _simple_merge(text, rule, llm_entities)
    warnings.extend(notes)
    result.warnings = warnings
    result.latency_ms = latency
    return result
