"""实验5 最小 RAG 示例：本地知识库、BM25 关键词检索、本地模型生成。"""
from __future__ import annotations

import json
import math
import os
import re
import time

from openai import OpenAI

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
ART = os.path.join(ROOT, "artifacts", "exp5")
os.makedirs(ART, exist_ok=True)

KNOWLEDGE = [
    {"id": "S1", "title": "支持的输入格式",
     "content": "软件支持粘贴中文文本，以及导入UTF-8编码的TXT和DOCX文件。当前版本不支持图片、扫描PDF和音视频。"},
    {"id": "S2", "title": "检测类型",
     "content": "基础版本使用规则识别手机号、邮箱和身份证号；加入本地模型后还会识别姓名和地址。姓名和地址属于语义候选，需要人工复核。"},
    {"id": "S3", "title": "人工复核与导出",
     "content": "用户需要逐项确认或忽略候选项。全部处理完成后才能导出，导出时生成新的TXT文件，不覆盖原文件。"},
    {"id": "S4", "title": "隐私边界",
     "content": "原始文本默认只在本机处理，云端模型不接收待脱敏原文。日志只记录编号、数量和耗时，不记录原文。当前模型运行在本地Ollama。"},
    {"id": "S5", "title": "模型失败降级",
     "content": "本地模型不可用时，系统切换到规则模式，仍能检测手机号、邮箱和身份证号，但姓名和地址可能遗漏，需要人工检查。"},
    {"id": "S6", "title": "任务状态与限制",
     "content": "空文本和超过50000字的文本会被拒绝；未完成复核不能导出；取消后的任务不能继续检测。任务只保存在进程内存，服务重启后丢失。"},
    {"id": "S7", "title": "检测局限",
     "content": "本软件是分享前的辅助工具，不能保证检测出所有个人信息，也不能保证零漏报；姓名、地址等语义信息可能遗漏，导出前需要人工复核。"},
]


def tokenize(text: str) -> list[str]:
    text = text.lower()
    words = re.findall(r"[a-z0-9]+", text)
    cjk = re.findall(r"[\u4e00-\u9fff]", text)
    bigrams = ["".join(cjk[i:i + 2]) for i in range(max(0, len(cjk) - 1))]
    return words + cjk + bigrams


class BM25:
    def __init__(self, docs: list[dict], k1: float = 1.5, b: float = 0.75):
        self.docs = docs
        self.k1, self.b = k1, b
        self.tokens = [tokenize(d["title"] + " " + d["content"]) for d in docs]
        self.df: dict[str, int] = {}
        for toks in self.tokens:
            for t in set(toks):
                self.df[t] = self.df.get(t, 0) + 1
        self.avg_len = sum(len(t) for t in self.tokens) / max(1, len(self.tokens))

    def score(self, query: str, doc_idx: int) -> float:
        q = set(tokenize(query))
        d = self.tokens[doc_idx]
        n = len(self.docs)
        total = 0.0
        for t in q:
            f = d.count(t)
            if not f:
                continue
            idf = math.log(1 + (n - self.df.get(t, 0) + 0.5) / (self.df.get(t, 0) + 0.5))
            denom = f + self.k1 * (1 - self.b + self.b * len(d) / self.avg_len)
            total += idf * f * (self.k1 + 1) / denom
        return total

    def retrieve(self, query: str, k: int = 3, min_score: float = 1.0):
        scored = [(self.score(query, i), self.docs[i]) for i in range(len(self.docs))]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{"score": round(s, 3), **d} for s, d in scored[:k] if s >= min_score]


def ask_model(query: str, hits: list[dict], version: str = "v2",
              base_url: str = "http://127.0.0.1:11434/v1", model: str = "qwen2.5:1.5b") -> str:
    client = OpenAI(api_key="ollama", base_url=base_url, timeout=20)
    if version == "v1":
        system = "你是一个软件帮助问答助手，请根据资料回答问题。"
    else:
        system = ("只根据给定资料回答软件帮助问题，不得使用资料之外的知识；回答简洁；"
                  "资料不能回答时只写“资料不足，无法回答”。")
    context = "\n".join(f"[{h['id']}] {h['title']}：{h['content']}" for h in hits)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": f"资料：\n{context}\n\n问题：{query}"}],
            temperature=0, max_tokens=300,
        )
        answer = (resp.choices[0].message.content or "").strip()
    except Exception as exc:
        return f"模型调用失败：{type(exc).__name__}：{exc}"[:200]
    if version == "v2" and hits and "资料不足" not in answer and "依据" not in answer and "[S" not in answer:
        answer += " 依据：" + "".join(f"[{h['id']}]" for h in hits)
    return answer


def ask_direct(query: str) -> str:
    client = OpenAI(api_key="ollama", base_url="http://127.0.0.1:11434/v1", timeout=60)
    resp = client.chat.completions.create(
        model="qwen2.5:1.5b",
        messages=[{"role": "system", "content": "你是软件帮助问答助手，请简要回答问题。"},
                  {"role": "user", "content": query}],
        temperature=0, max_tokens=300,
    )
    return (resp.choices[0].message.content or "").strip()


def main():
    idx = BM25(KNOWLEDGE)
    questions = [
        "软件支持哪些输入格式？",
        "模型不可用时系统会怎样处理？",
        "软件是否保证检测出所有个人信息？",
        "黄山市今天的天气怎么样？",
    ]
    records = []
    for q in questions:
        hits = idx.retrieve(q, k=1, min_score=6.0)
        t0 = time.perf_counter()
        rag = ask_model(q, hits, "v2")
        rag_ms = round((time.perf_counter() - t0) * 1000, 1)
        t0 = time.perf_counter()
        direct = ask_direct(q)
        direct_ms = round((time.perf_counter() - t0) * 1000, 1)
        records.append({"question": q, "hits": hits, "rag": rag, "rag_ms": rag_ms,
                        "direct": direct, "direct_ms": direct_ms})
    # prompt v1 与 v2 的各一条对比
    v1_q = "模型不可用时系统会怎样处理？"
    v1_hits = idx.retrieve(v1_q, k=1, min_score=6.0)
    pv1 = ask_model(v1_q, v1_hits, "v1")
    pv2 = next(r["rag"] for r in records if r["question"] == v1_q)
    out = {"knowledge_count": len(KNOWLEDGE), "records": records,
           "prompt_compare": {"question": v1_q, "v1": pv1, "v2": pv2}}
    path = os.path.join(ART, "rag_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for r in records:
        print("Q:", r["question"])
        print("  hits:", [(h["id"], h["score"]) for h in r["hits"]])
        print("  rag:", r["rag"].replace("\n", " ")[:160])
        print("  direct:", r["direct"].replace("\n", " ")[:160])
    print("PROMPT V1:", pv1.replace("\n", " ")[:200])
    print("PROMPT V2:", pv2.replace("\n", " ")[:200])
    print("saved", path)


if __name__ == "__main__":
    main()
