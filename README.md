# AI 对话与文档隐私脱敏助手 —— 实验6：工具调用、Agent 与 Harness 实现

在实验 4 规则检测、人工复核、脱敏预览，以及实验 5 LLM/RAG 的基础上，本实验实现一个
**单 Agent + 运行时 Harness**：模型根据任务目标与工具结果决定下一步操作，程序负责
工具分发、参数与权限检查、结果检查、停止控制和日志记录。

## 模块结构

```
app/
├── detectors/rule_detector.py   # 规则检测器（手机号/邮箱/身份证号）
├── redaction/redactor.py        # 一致占位符替换引擎
├── store.py                     # 进程内任务存储
└── agent/
    ├── schemas.py               # 数据结构与运行配置
    ├── tools.py                 # 工具 Schema、白名单、参数校验、执行分发
    ├── llm.py                   # 真实 deepseek-chat 客户端 + 确定性 Mock
    ├── agent.py                 # Agent 循环（模型 <-> 工具）
    ├── harness.py               # 运行时 Harness（上下文/执行/检查/停止/日志）
    ├── logger.py                # 脱敏日志
    └── cli.py                   # 命令行入口
tests/
├── test_tools.py                # 工具接口测试
├── test_agent.py                # Agent 循环测试
└── test_harness.py              # Harness 与结果检查测试
```

## 工具清单

| 工具 | 说明 | 是否修改数据 | 是否需确认 |
|------|------|------------|-----------|
| `detect_entities` | 规则检测手机号/邮箱/身份证号候选 | 否（只读） | 否 |
| `get_task_summary` | 查询任务状态与候选 | 否（只读） | 否 |
| `apply_redaction` | 一致占位符脱敏替换 | 是 | 是（人工确认） |

## 运行

```bash
# 离线演示（无需 API Key，使用确定性 Mock 模型，自动同意脱敏）
python -m app.agent.cli --mock --auto-confirm yes \
  --text "联系人张伟，手机号13800138000，邮箱zhang@example.com。"

# 交互式确认（省略 --auto-confirm，运行中手动输入 y/N）
python -m app.agent.cli --mock \
  --text "联系人张伟，手机号13800138000，邮箱zhang@example.com。"

# 真实模型（先配置 .env 中的 LLM_API_KEY）
python -m app.agent.cli --text "..."

# 运行测试
python -m pytest -q
```

运行日志写入 `logs/agent.log`，日志已对手机号/邮箱/身份证号与密钥做脱敏处理。
