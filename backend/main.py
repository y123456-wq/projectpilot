"""HTTP API for Research Agent Team."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from backend.agent_orchestrator import AgentOrchestrator


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_INDEX = BASE_DIR / "frontend" / "index.html"

app = FastAPI(
    title="Research Agent Team",
    description="A portfolio-ready multi-agent research assistant.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = AgentOrchestrator()


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=500)


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    if not FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend file not found.")
    return FRONTEND_INDEX.read_text(encoding="utf-8")


@app.get("/api/status")
async def status() -> dict:
    return orchestrator.status()


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "service": "Research Agent Team",
        "version": app.version,
        "mode": orchestrator.status()["mode"],
    }


@app.get("/api/showcase")
async def showcase() -> dict:
    return {
        "project": "Research Agent Team",
        "tagline": "A Python multi-agent research assistant for course demos and portfolio interviews.",
        "course_value": [
            "Runs reliably in local-demo mode without API keys.",
            "Maps clearly to Who, Why, What, and How presentation requirements.",
            "Includes source code, tests, run scripts, and delivery documentation.",
        ],
        "career_value": [
            "Demonstrates agent workflow design instead of a single chatbot prompt.",
            "Shows tool abstraction, memory, traceability, evaluation, and action planning.",
            "Uses FastAPI and structured JSON APIs suitable for backend engineering interviews.",
        ],
        "core_modules": [
            "MemoryAgent",
            "PlannerAgent",
            "ResearchAgent",
            "KnowledgeSearchTool",
            "AnalystAgent",
            "VerifierAgent",
            "ActionPlannerAgent",
            "EvaluationAgent",
            "ReporterAgent",
        ],
    }


@app.post("/api/research")
async def research(request: ResearchRequest) -> dict:
    query = request.query.strip()
    if len(query) < 2:
        raise HTTPException(status_code=400, detail="Query is too short.")
    try:
        result = await orchestrator.run(query)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return result.__dict__
