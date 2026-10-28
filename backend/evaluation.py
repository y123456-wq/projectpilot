"""Deterministic quality evaluation for agent outputs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class EvalCriterion:
    name: str
    score: float
    reason: str


class QualityEvaluator:
    """Scores a workflow result on practical portfolio criteria."""

    def evaluate(
        self,
        evidence: list[dict[str, Any]],
        findings: list[str],
        trace: list[dict[str, str]],
        action_plan: list[dict[str, str]],
    ) -> dict[str, Any]:
        criteria = [
            self._score_grounding(evidence),
            self._score_completeness(findings),
            self._score_traceability(trace),
            self._score_actionability(action_plan),
        ]
        overall = round(sum(item.score for item in criteria) / len(criteria), 2)
        return {
            "overall_score": overall,
            "label": "production-demo-ready" if overall >= 0.8 else "needs-improvement",
            "criteria": [asdict(item) for item in criteria],
        }

    def _score_grounding(self, evidence: list[dict[str, Any]]) -> EvalCriterion:
        has_sources = all(item.get("source") for item in evidence)
        enough = len(evidence) >= 4
        score = 1.0 if has_sources and enough else 0.6
        return EvalCriterion(
            name="grounding",
            score=score,
            reason="Evidence includes sources and enough retrieved items." if score == 1.0 else "Evidence is thin.",
        )

    def _score_completeness(self, findings: list[str]) -> EvalCriterion:
        score = 1.0 if len(findings) >= 5 else 0.7
        return EvalCriterion(
            name="completeness",
            score=score,
            reason="Findings cover multiple implementation and reliability angles.",
        )

    def _score_traceability(self, trace: list[dict[str, str]]) -> EvalCriterion:
        agents = {item.get("agent") for item in trace}
        expected = {
            "MemoryAgent",
            "PlannerAgent",
            "ResearchAgent",
            "AnalystAgent",
            "VerifierAgent",
            "ActionPlannerAgent",
            "ReporterAgent",
        }
        score = round(len(agents & expected) / len(expected), 2)
        return EvalCriterion(
            name="traceability",
            score=score,
            reason="Workflow exposes each major agent step.",
        )

    def _score_actionability(self, action_plan: list[dict[str, str]]) -> EvalCriterion:
        useful = [
            item
            for item in action_plan
            if item.get("title") and item.get("owner") and item.get("effort")
        ]
        score = 1.0 if len(useful) >= 4 else 0.65
        return EvalCriterion(
            name="actionability",
            score=score,
            reason="Action plan has owners and effort estimates for presentation preparation.",
        )

