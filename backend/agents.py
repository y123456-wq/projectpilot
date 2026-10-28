"""Specialized agents used by the research workflow."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from backend.config import AppConfig
from backend.tools import KnowledgeSearchTool


@dataclass
class Evidence:
    title: str
    source: str
    snippet: str
    confidence: float


@dataclass
class AgentStep:
    agent: str
    status: str
    detail: str


class LLMClient:
    """Small OpenAI-compatible client using the Python standard library."""

    def __init__(self, config: AppConfig):
        self.config = config

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        if not self.config.llm_enabled:
            raise RuntimeError("LLM is disabled because OPENAI_API_KEY is not configured.")
        return await asyncio.to_thread(self._complete_sync, system_prompt, user_prompt)

    def _complete_sync(self, system_prompt: str, user_prompt: str) -> str:
        endpoint = self.config.openai_base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.llm_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.openai_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.request_timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM request failed: HTTP {exc.code} {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed: {exc.reason}") from exc

        return data["choices"][0]["message"]["content"].strip()


class PlannerAgent:
    """Breaks a broad research question into practical subtopics."""

    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(self, query: str) -> tuple[list[str], str]:
        fallback = self._fallback_plan(query)
        if not self.llm.config.llm_enabled:
            return fallback, "Local planner created a deterministic plan."

        prompt = (
            "Create 4 focused research subtopics for this question. "
            "Return only a JSON array of strings.\n\n"
            f"Question: {query}"
        )
        try:
            text = await self.llm.complete(
                "You are a precise research planning agent.", prompt
            )
            data = json.loads(_extract_json(text))
            topics = [str(item).strip() for item in data if str(item).strip()]
            return (topics[:4] or fallback), "Planner used the configured LLM."
        except Exception:
            return fallback, "Planner fell back to the local plan after an LLM parse error."

    def _fallback_plan(self, query: str) -> list[str]:
        core = query.strip(" ?!,.") or "the topic"
        return [
            f"Background and problem definition of {core}",
            f"Current technical approaches related to {core}",
            f"Application value, risks, and limitations of {core}",
            f"Implementation roadmap and evaluation metrics for {core}",
        ]


class ResearchAgent:
    """Collects evidence from a curated local knowledge base."""

    KNOWLEDGE_BASE: list[Evidence] = [
        Evidence(
            title="Agentic workflow patterns",
            source="local://agent-patterns",
            snippet=(
                "Reliable agent systems usually combine planning, tool use, memory, "
                "guardrails, and evaluation instead of relying on a single prompt."
            ),
            confidence=0.88,
        ),
        Evidence(
            title="RAG for grounded answers",
            source="local://rag",
            snippet=(
                "Retrieval augmented generation improves trust by grounding model output "
                "in external documents and exposing citations or evidence."
            ),
            confidence=0.9,
        ),
        Evidence(
            title="Multi-agent collaboration",
            source="local://multi-agent",
            snippet=(
                "Splitting work across planner, researcher, analyst, verifier, and reporter "
                "agents makes reasoning steps observable and easier to debug."
            ),
            confidence=0.84,
        ),
        Evidence(
            title="Evaluation for LLM apps",
            source="local://evaluation",
            snippet=(
                "Production LLM applications need task success metrics, regression tests, "
                "latency checks, and human-readable traces for failure analysis."
            ),
            confidence=0.86,
        ),
        Evidence(
            title="Career-ready AI project scope",
            source="local://portfolio",
            snippet=(
                "A portfolio project is stronger when it has a working UI, clear architecture, "
                "error handling, tests, and a README that explains tradeoffs."
            ),
            confidence=0.82,
        ),
        Evidence(
            title="Risk control in agents",
            source="local://guardrails",
            snippet=(
                "Useful guardrails include input validation, bounded tool calls, structured "
                "outputs, timeout handling, and fallback behavior."
            ),
            confidence=0.87,
        ),
    ]

    def __init__(self):
        self.search_tool = KnowledgeSearchTool(self.KNOWLEDGE_BASE)

    async def run(self, subtopics: list[str]) -> tuple[list[Evidence], dict[str, Any], str]:
        tool_result = await self.search_tool.execute(" ".join(subtopics), limit=5)
        evidence = [Evidence(**item) for item in tool_result.output]
        tool_trace = {
            "tool": tool_result.tool_id,
            "latency_ms": tool_result.latency_ms,
            "result_count": len(tool_result.output),
            "input_schema": self.search_tool.spec.input_schema,
        }
        return evidence, tool_trace, f"Researcher selected {len(evidence)} evidence items."


class AnalystAgent:
    """Turns evidence into findings and implementation implications."""

    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(
        self,
        query: str,
        evidence: list[Evidence],
        memory: dict[str, Any],
    ) -> tuple[list[str], str]:
        fallback = self._fallback_analysis(query, evidence, memory)
        if not self.llm.config.llm_enabled:
            return fallback, "Local analyst generated structured findings."

        context = "\n".join(f"- {e.title}: {e.snippet}" for e in evidence)
        memory_context = "\n".join(
            f"- {item['title']}: {item['note']}" for item in memory.get("used_items", [])
        )
        prompt = (
            "Analyze the evidence for the user's question. "
            "Return 5 concise Chinese bullet points.\n\n"
            f"Question: {query}\n\nMemory:\n{memory_context}\n\nEvidence:\n{context}"
        )
        try:
            text = await self.llm.complete("You are a senior AI product analyst.", prompt)
            findings = _split_bullets(text)
            return (findings or fallback), "Analyst used the configured LLM."
        except Exception:
            return fallback, "Analyst fell back to local analysis after an LLM error."

    def _fallback_analysis(
        self,
        query: str,
        evidence: list[Evidence],
        memory: dict[str, Any],
    ) -> list[str]:
        memory_titles = ", ".join(item["title"] for item in memory.get("used_items", []))
        return [
            "Agent projects should expose intermediate reasoning steps, because recruiters can inspect how planning, retrieval, analysis, and verification cooperate.",
            "A good one-week scope is a narrow research assistant with clear inputs and outputs instead of a broad autonomous platform.",
            "RAG-style evidence grounding is valuable, but the demo must also work without external services to avoid presentation failure.",
            "The strongest engineering signal comes from input validation, memory-aware context, tool boundaries, deterministic fallback behavior, and automated tests.",
            f"Project memory adds practical constraints to the answer, especially: {memory_titles}.",
            f"For this topic, the collected evidence supports building a practical workflow around: {query}.",
        ]


class VerifierAgent:
    """Checks whether the workflow output is complete enough to present."""

    def run(self, query: str, evidence: list[Evidence], findings: list[str]) -> tuple[dict[str, Any], str]:
        checks = {
            "has_question": bool(query.strip()),
            "enough_evidence": len(evidence) >= 3,
            "enough_findings": len(findings) >= 4,
            "all_evidence_has_sources": all(bool(item.source) for item in evidence),
        }
        score = sum(1 for value in checks.values() if value) / len(checks)
        result = {
            "score": round(score, 2),
            "checks": checks,
            "recommendation": "ready" if score >= 0.75 else "needs_more_work",
        }
        return result, f"Verifier completed {sum(checks.values())}/{len(checks)} checks."


class ReporterAgent:
    """Creates the final user-facing report."""

    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(
        self,
        query: str,
        subtopics: list[str],
        evidence: list[Evidence],
        findings: list[str],
        verification: dict[str, Any],
        memory: dict[str, Any],
        action_plan: list[dict[str, str]],
        evaluation: dict[str, Any],
    ) -> tuple[str, str]:
        fallback = self._fallback_report(
            query, subtopics, evidence, findings, verification, memory, action_plan, evaluation
        )
        if not self.llm.config.llm_enabled:
            return fallback, "Local reporter produced the final Markdown report."

        evidence_text = "\n".join(f"- {e.title} ({e.source}): {e.snippet}" for e in evidence)
        findings_text = "\n".join(f"- {item}" for item in findings)
        memory_text = "\n".join(f"- {item['title']}: {item['note']}" for item in memory["used_items"])
        action_text = "\n".join(
            f"- {item['title']} ({item['owner']}, {item['effort']}): {item['detail']}"
            for item in action_plan
        )
        prompt = (
            "Write a polished Chinese Markdown research report. "
            "Sections: conclusion, architecture, evidence, risks, next steps.\n\n"
            f"Question: {query}\n\nPlan:\n{subtopics}\n\nMemory:\n{memory_text}\n\n"
            f"Evidence:\n{evidence_text}\n\nFindings:\n{findings_text}\n\n"
            f"Action plan:\n{action_text}\n\nVerification:\n{verification}\nEvaluation:\n{evaluation}"
        )
        try:
            text = await self.llm.complete("You are a portfolio project report writer.", prompt)
            return text, "Reporter used the configured LLM."
        except Exception:
            return fallback, "Reporter fell back to local report after an LLM error."

    def _fallback_report(
        self,
        query: str,
        subtopics: list[str],
        evidence: list[Evidence],
        findings: list[str],
        verification: dict[str, Any],
        memory: dict[str, Any],
        action_plan: list[dict[str, str]],
        evaluation: dict[str, Any],
    ) -> str:
        plan = "\n".join(f"- {item}" for item in subtopics)
        findings_text = "\n".join(f"- {item}" for item in findings)
        evidence_text = "\n".join(
            f"- **{item.title}** ({item.source}, confidence {item.confidence:.2f}): {item.snippet}"
            for item in evidence
        )
        memory_text = "\n".join(
            f"- **{item['title']}**: {item['note']}" for item in memory.get("used_items", [])
        )
        action_text = "\n".join(
            f"- **{item['title']}** ({item['owner']}, {item['effort']}): {item['detail']}"
            for item in action_plan
        )
        return (
            f"## Research Question\n{query}\n\n"
            "## Executive Summary\n"
            "This project uses a multi-agent workflow to turn an open-ended question into "
            "a structured, evidence-backed report. The design is intentionally scoped for "
            "a one-week portfolio project: it is small enough to finish, but complete enough "
            "to show backend design, agent orchestration, frontend interaction, and testing.\n\n"
            "## Agent Plan\n"
            f"{plan}\n\n"
            "## Key Findings\n"
            f"{findings_text}\n\n"
            "## Memory Context\n"
            f"{memory_text}\n\n"
            "## Evidence Used\n"
            f"{evidence_text}\n\n"
            "## Action Plan\n"
            f"{action_text}\n\n"
            "## Quality Gate\n"
            f"- Verification score: {verification['score']}\n"
            f"- Recommendation: {verification['recommendation']}\n\n"
            "## Evaluation\n"
            f"- Overall score: {evaluation['overall_score']}\n"
            f"- Label: {evaluation['label']}\n\n"
            "## Next Steps\n"
            "- Add a real web search connector such as Tavily or Bing Search.\n"
            "- Store user documents and add vector retrieval for personal knowledge bases.\n"
            "- Add evaluation datasets to compare different model prompts and workflows.\n"
        )


class ActionPlannerAgent:
    """Creates a practical execution plan from the research result."""

    def run(
        self,
        query: str,
        findings: list[str],
        verification: dict[str, Any],
    ) -> tuple[list[dict[str, str]], str]:
        action_plan = [
            {
                "title": "Stabilize the demo path",
                "detail": "Use local-demo mode as the default presentation path, and keep LLM mode optional.",
                "owner": "developer",
                "effort": "0.5 day",
            },
            {
                "title": "Explain the agent workflow",
                "detail": "Prepare a short story around memory, planning, tool use, evaluation, and reporting.",
                "owner": "presenter",
                "effort": "0.5 day",
            },
            {
                "title": "Add one real extension",
                "detail": "Connect either a real search API or a small uploaded document corpus after the course demo.",
                "owner": "developer",
                "effort": "1-2 days",
            },
            {
                "title": "Record proof of reliability",
                "detail": "Run tests and capture a screenshot or short video showing trace, tool calls, and eval scores.",
                "owner": "presenter",
                "effort": "0.5 day",
            },
        ]
        if verification.get("recommendation") != "ready":
            action_plan.insert(
                0,
                {
                    "title": "Improve quality gate",
                    "detail": "Add more evidence and findings before presenting this answer.",
                    "owner": "developer",
                    "effort": "0.5 day",
                },
            )
        return action_plan, f"Action planner produced {len(action_plan)} practical steps."


def _extract_json(text: str) -> str:
    start = min((idx for idx in [text.find("["), text.find("{")] if idx >= 0), default=0)
    end = max(text.rfind("]"), text.rfind("}"))
    if end < start:
        return text
    return text[start : end + 1]


def _split_bullets(text: str) -> list[str]:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip("-*0123456789.) ")
        if line:
            lines.append(line)
    return lines[:6]
