"""实验5 连接失败测试：把模型地址指向未监听端口。"""
from app.rag.rag import ask_model, BM25, KNOWLEDGE

idx = BM25(KNOWLEDGE)
hits = idx.retrieve("模型不可用时系统会怎样处理？", k=1, min_score=6.0)
print(ask_model("模型不可用时系统会怎样处理？", hits, base_url="http://127.0.0.1:11435/v1"))
