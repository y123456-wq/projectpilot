# ProjectPilot

一个 Python 多智能体研究编排服务：给定研究问题，系统按「记忆 → 规划 → 检索 → 分析 → 校验 → 行动规划 → 质量评估 → 报告生成」的工作流逐节点执行，产出可追溯的证据、工具调用记录、质量评分与可执行计划。

## 设计要点

- **工作流图（DAG）**：八个节点各司其职，节点间以结构化上下文传递产物，便于独立调试与替换。
- **记忆与工具抽象**：MemoryAgent 保存上下文，KnowledgeSearchTool 统一检索入口，节点只依赖抽象接口。
- **可追溯**：每个节点记录 tool_calls、evidence 与 eval score，报告同时给出来源与行动建议。
- **双运行模式**：local-demo 无需 API Key、网络或模型额度即可完整演示；配置 OPENAI_API_KEY 后切换真实 LLM。
- **契约驱动**：FastAPI + Pydantic 定义请求/响应契约，接口层与编排逻辑解耦。

## 技术栈

- 后端：Python、FastAPI、Pydantic、uvicorn
- 前端：原生 HTML / CSS / JavaScript（无构建步骤）
- LLM：OpenAI-compatible Chat Completions API（可选）
- 测试：Python unittest

## 目录结构

```
backend/
  agent_orchestrator.py   # 工作流编排与节点调度
  agents.py               # 各职能 Agent 实现
  memory.py               # 记忆上下文
  tools.py                # 检索工具抽象
  evaluation.py           # 质量评估
  config.py / main.py     # 配置与 FastAPI 接口
frontend/                 # 单页交互界面
tests/                    # 回归测试
```

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/status | 服务状态 |
| GET | /api/health | 健康检查 |
| GET | /api/showcase | 演示样例 |
| POST | /api/research | 提交研究问题，返回完整工作流结果 |

## 快速开始

安装依赖并启动服务：

    pip install -r requirements.txt
    python -m uvicorn backend.main:app --reload

浏览器打开 http://127.0.0.1:8000 。Windows 用户也可双击 run_demo.bat 一键演示。

可选真实 LLM 模式：设置环境变量 OPENAI_API_KEY 与 LLM_MODEL（如 gpt-4o-mini）后再启动；如需自定义服务商，设置 OPENAI_BASE_URL。

## 测试

    python -m unittest discover -s tests

覆盖本地工作流完整链路、health 与 showcase 接口共 3 个回归用例。
