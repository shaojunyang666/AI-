# AI 对话与文档隐私脱敏助手

最终个人软件：在本地对聊天记录、课程材料或工作文档中的个人信息做检测、人工复核和脱敏导出。
网页主流程支持粘贴文本、规则与本地模型联合检测、逐项确认/忽略/改类、预览并导出新的 TXT 文件。
项目另外保留两个可独立调用的模块：使用帮助 RAG 问答，以及带工具白名单和人工确认的 Agent/Harness。

仓库：<https://github.com/shaojunyang666/AI-.git>

## 环境与依赖

- Windows 10/11，Python 3.11 及以上（本机验证环境为 Python 3.12/3.14）。
- 本地模型：Ollama + `qwen2.5:1.5b`，默认地址 `http://127.0.0.1:11434`。
- 安装依赖：

```bash
pip install -r requirements.txt
```

- 启动或确认 Ollama 服务已运行：

```bash
ollama pull qwen2.5:1.5b
ollama serve
```

- 模型地址和模型名在 `app/ai/config.json` 中修改；本地 Ollama 使用占位 key，不需要云端 API Key。
  如果以后接入云端模型，复制 `.env.example` 为 `.env` 并填写真实密钥，不要把 `.env` 提交到仓库。

## 启动网页

```bash
python -m uvicorn web.app:app --host 127.0.0.1 --port 8010
```

浏览器打开 <http://127.0.0.1:8010>。

操作顺序：

1. 在“待处理文本”中粘贴一段包含姓名、手机号、邮箱、身份证号和地址的虚构文本，点击“开始检测”。
2. 查看候选列表和高亮，确认、忽略或修改候选类型；也可以使用“全部确认”。
3. 点击“生成脱敏结果”，查看替换后的正文，点击导出生成新的 TXT 文件到 `exports/`。

本地模型不可用时，页面会退回规则模式并提示姓名、地址可能遗漏；未复核时不能导出。
任务只保存在进程内存中，服务重启后需要重新输入。

## 辅助模块与测试入口

```bash
# RAG 使用帮助：7 条知识、BM25 Top-1、本地模型；超范围问题返回资料不足
python -m app.rag.rag

# RAG 连接失败测试：把地址临时指向未监听端口
python -m app.rag.error_test

# Agent/Harness 离线演示：不依赖模型 API，自动确认写操作
python -m app.agent.cli --mock --auto-confirm yes \
  --text "联系人张伟，手机号13800138000，邮箱zhang@example.com。"

# 评测与安全测试
python -m pytest -q
python -m app.ai.evaluate_exp9 --label r2
AI_FORCE_DOWN=1 python -m app.ai.evaluate_exp9 --label fallback
python -m app.ai.security_eval_exp10
```

数据文件：

- `artifacts/eval_v2.json`：实验7的语义识别评测。
- `artifacts/exp9/results_r2.json`：实验9第二轮 20 条功能用例结果。
- `artifacts/exp10/security_results.json`：18 条安全用例结果。
- `report/`：实验1—10报告和最终设计实现文档的生成结果。

## 主要代码

```
app/
├── detectors/rule_detector.py      规则检测（手机号/邮箱/身份证号）
├── redaction/redactor.py           一致占位符替换
├── store.py                        进程内任务存储
├── ai/
│   ├── pipeline.py                 分块、送模前遮蔽、模型结果合并与跨度检查
│   ├── semantic_detector.py        本地模型 JSON 输出解析与校验
│   ├── prompts/                    Prompt v1/v2/v3
│   ├── evaluate_exp9.py            20 条功能用例评测
│   └── security_eval_exp10.py      18 条安全用例
├── rag/rag.py                      BM25 检索 + 本地模型帮助问答
├── agent/                          Agent 循环、工具、Harness、脱敏日志
└── web/app.py + web/static/        FastAPI 接口与单页界面
tests/                              单元测试和实验9/10回归用例
```

## 当前限制

- 网页版只支持粘贴文本，未接入图片/扫描 PDF 的 OCR；TXT/DOCX 文件上传未完成。
- 姓名、地址识别依赖本地 1.5B 小模型，长句和多实体场景仍可能漏检。
- 没有用户账号和权限系统；任务只保存于内存；日志不会自动轮转。
- RAG 知识库只有 7 条，检索采用 BM25 和 Top-1，云端模型调用未在最终环境验证。
- 确认提示会向本机用户显示候选原值，共享屏幕或录屏时需要注意。
