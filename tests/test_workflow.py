"""Basic regression tests for the local multi-agent workflow."""

from __future__ import annotations

import asyncio
import unittest

from backend.agent_orchestrator import AgentOrchestrator
from backend.config import AppConfig
from backend.main import health, showcase


class WorkflowTest(unittest.TestCase):
    def test_local_workflow_returns_complete_result(self) -> None:
        config = AppConfig(openai_api_key="")
        orchestrator = AgentOrchestrator(config)

        result = asyncio.run(
            orchestrator.run("How can I build a portfolio-ready AI agent project?")
        )

        self.assertEqual(result.mode, "local-demo")
        self.assertGreaterEqual(len(result.subtopics), 4)
        self.assertGreaterEqual(len(result.evidence), 3)
        self.assertGreaterEqual(len(result.findings), 4)
        self.assertGreaterEqual(result.verification["score"], 0.75)
        self.assertGreaterEqual(result.evaluation["overall_score"], 0.8)
        self.assertIn("Research Question", result.report)
        self.assertIn("Memory Context", result.report)
        self.assertIn("Action Plan", result.report)
        self.assertEqual(len(result.trace), 8)
        self.assertEqual(result.workflow["id"], "portfolio-research-workflow")
        self.assertGreaterEqual(len(result.memory["used_items"]), 1)
        self.assertEqual(result.tool_calls[0]["tool"], "knowledge-search")
        self.assertGreaterEqual(result.tool_calls[0]["result_count"], 3)
        self.assertGreaterEqual(len(result.action_plan), 4)


class ApiTest(unittest.TestCase):
    def test_health_endpoint(self) -> None:
        data = asyncio.run(health())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["service"], "Research Agent Team")

    def test_showcase_endpoint(self) -> None:
        data = asyncio.run(showcase())
        self.assertIn("course_value", data)
        self.assertIn("career_value", data)
        self.assertIn("MemoryAgent", data["core_modules"])


if __name__ == "__main__":
    unittest.main()
