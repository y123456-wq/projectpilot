"""Workflow orchestration for the multi-agent research assistant."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Any

from backend.agents import (
    AgentStep,
    ActionPlannerAgent,
    AnalystAgent,
    LLMClient,
    PlannerAgent,
    ReporterAgent,
    ResearchAgent,
    VerifierAgent,
)
from backend.config import AppConfig
from backend.evaluation import QualityEvaluator
from backend.memory import ProjectMemory


@dataclass
class ResearchResult:
    query: str
    mode: str
    elapsed_ms: int
    workflow: dict[str, Any]
    memory: dict[str, Any]
    subtopics: list[str]
    evidence: list[dict[str, Any]]
    findings: list[str]
    verification: dict[str, Any]
    evaluation: dict[str, Any]
    action_plan: list[dict[str, str]]
    report: str
    trace: list[dict[str, str]]
    tool_calls: list[dict[str, Any]]


class AgentOrchestrator:
    """Coordinates planner, researcher, analyst, verifier, and reporter agents."""

    def __init__(self, config: AppConfig | None = None):
        self.config = config or AppConfig()
        llm = LLMClient(self.config)
        self.memory = ProjectMemory()
        self.planner = PlannerAgent(llm)
        self.researcher = ResearchAgent()
        self.analyst = AnalystAgent(llm)
        self.verifier = VerifierAgent()
        self.action_planner = ActionPlannerAgent()
        self.evaluator = QualityEvaluator()
        self.reporter = ReporterAgent(llm)

    def status(self) -> dict[str, Any]:
        return {
            "llm_enabled": self.config.llm_enabled,
            "mode": "llm" if self.config.llm_enabled else "local-demo",
            "model": self.config.llm_model,
            "base_url": self.config.openai_base_url,
        }

    async def run(self, query: str) -> ResearchResult:
        started = time.perf_counter()
        trace: list[AgentStep] = []
        tool_calls: list[dict[str, Any]] = []

        memory = self.memory.retrieve(query)
        trace.append(
            AgentStep(
                "MemoryAgent",
                "completed",
                f"Retrieved {len(memory['used_items'])} relevant memory items.",
            )
        )

        subtopics, detail = await self.planner.run(query)
        trace.append(AgentStep("PlannerAgent", "completed", detail))

        evidence, tool_trace, detail = await self.researcher.run(subtopics)
        tool_calls.append(tool_trace)
        trace.append(AgentStep("ResearchAgent", "completed", detail))

        findings, detail = await self.analyst.run(query, evidence, memory)
        trace.append(AgentStep("AnalystAgent", "completed", detail))

        verification, detail = self.verifier.run(query, evidence, findings)
        trace.append(AgentStep("VerifierAgent", "completed", detail))

        action_plan, detail = self.action_planner.run(query, findings, verification)
        trace.append(AgentStep("ActionPlannerAgent", "completed", detail))

        evaluation = self.evaluator.evaluate(
            evidence=[asdict(item) for item in evidence],
            findings=findings,
            trace=[asdict(item) for item in trace],
            action_plan=action_plan,
        )
        trace.append(
            AgentStep(
                "EvaluationAgent",
                "completed",
                f"Overall quality score is {evaluation['overall_score']}.",
            )
        )

        report, detail = await self.reporter.run(
            query=query,
            subtopics=subtopics,
            evidence=evidence,
            findings=findings,
            verification=verification,
            memory=memory,
            action_plan=action_plan,
            evaluation=evaluation,
        )
        trace.append(AgentStep("ReporterAgent", "completed", detail))

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return ResearchResult(
            query=query,
            mode="llm" if self.config.llm_enabled else "local-demo",
            elapsed_ms=elapsed_ms,
            workflow={
                "id": "portfolio-research-workflow",
                "style": "memory-aware deterministic graph",
                "nodes": [
                    "MemoryAgent",
                    "PlannerAgent",
                    "ResearchAgent",
                    "AnalystAgent",
                    "VerifierAgent",
                    "ActionPlannerAgent",
                    "EvaluationAgent",
                    "ReporterAgent",
                ],
            },
            memory=memory,
            subtopics=subtopics,
            evidence=[asdict(item) for item in evidence],
            findings=findings,
            verification=verification,
            evaluation=evaluation,
            action_plan=action_plan,
            report=report,
            trace=[asdict(item) for item in trace],
            tool_calls=tool_calls,
        )
