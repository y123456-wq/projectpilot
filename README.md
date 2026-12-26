# Research Agent Team

A portfolio-ready Python multi-agent research assistant. Given a research question, the system runs a memory-aware workflow with planning, tool-based retrieval, analysis, verification, action planning, quality evaluation, and report generation.

## Highlights

- Multi-agent workflow: Memory, Planner, Researcher, Analyst, Verifier, ActionPlanner, Evaluation, and Reporter.
- Mastra-inspired engineering concepts: workflow graph, tool abstraction, memory context, traces, and eval scores, implemented in Python.
- Stable live demo: local-demo mode works without API keys, network access, or model quota.
- Optional real LLM mode: set `OPENAI_API_KEY` to use an OpenAI-compatible Chat Completions API.
- Practical output: not only a report, but also evidence, tool calls, quality scores, and an actionable plan with owner and effort.
- Regression tested: the core local workflow is covered by `unittest`.

## Tech Stack

- Backend: Python, FastAPI, Pydantic
- Frontend: HTML, CSS, JavaScript
- LLM: OpenAI-compatible Chat Completions API
- Tests: Python unittest

## Architecture

```text
User Question
    |
    v
MemoryAgent -> PlannerAgent -> ResearchAgent -> AnalystAgent -> VerifierAgent
                 |
                 v
          KnowledgeSearchTool
    |
    v
ActionPlannerAgent -> EvaluationAgent -> ReporterAgent
    |
    v
Trace + Memory + Tool Calls + Evidence + Eval Scores + Action Plan + Final Report
```

## Quick Start

For a live course demo on Windows, double-click:

```text
run_demo.bat
```

Or run in PowerShell:

```powershell
.\run_demo.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the server:

```bash
python -m uvicorn backend.main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

## Optional LLM Mode

Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="your_api_key"
$env:LLM_MODEL="gpt-4o-mini"
python -m uvicorn backend.main:app --reload
```

OpenAI-compatible provider:

```powershell
$env:OPENAI_BASE_URL="https://your-provider.example.com/v1"
$env:LLM_MODEL="your-model-name"
```

## Tests

```bash
python -m unittest discover -s tests
```

## Demo Script

Use `PRESENTATION.md` for the 8-minute presentation plan:

- 5 minutes: architecture and engineering explanation.
- 3 minutes: live demo and answer walkthrough.

Use `COURSE_DELIVERY.md` for the course requirement mapping:

- Who: what the team built.
- Why: problem and value.
- What: solution, architecture, and modules.
- How: key implementation details, difficulties, and solutions.

Use `INTERVIEW_GUIDE.md` for job interview talking points, and `SHOWCASE_ASSETS.md` for GitHub screenshots, demo video flow, and resume packaging.

## Resume Description

Research Agent Team: Built a Python multi-agent AI research assistant with FastAPI. Implemented a memory-aware workflow with Planner, Researcher, Analyst, Verifier, ActionPlanner, Evaluation, and Reporter modules. Added local-demo fallback, OpenAI-compatible LLM mode, trace visualization, tool-call inspection, evidence grounding, evaluation scores, and regression tests.

## One-Week Extension Roadmap

- Day 1: Understand the workflow and run the local demo.
- Day 2: Prepare the 8-minute presentation script.
- Day 3: Connect a real LLM API.
- Day 4: Add a real search API or document upload.
- Day 5: Improve evaluation criteria.
- Day 6: Record a demo video and capture screenshots.
- Day 7: Practice Q&A and polish the README.

## 开源与验证

### 本地复现

- `pip install -r requirements.txt`
- `python -m unittest discover -s tests -v`

持续集成配置见本仓库 Actions 页。

### 适用边界

基于 FastAPI + Pydantic 的项目材料整理工作流工具；无 API Key 时走本地确定性回退。
