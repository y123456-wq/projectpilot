"""Tool primitives inspired by production agent frameworks."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ToolSpec:
    id: str
    description: str
    input_schema: dict[str, str]


@dataclass(frozen=True)
class ToolResult:
    tool_id: str
    output: list[dict[str, Any]]
    latency_ms: int


class KnowledgeSearchTool:
    """Deterministic local retrieval tool used by the ResearchAgent."""

    spec = ToolSpec(
        id="knowledge-search",
        description="Retrieve grounded evidence from the local project knowledge base.",
        input_schema={"query": "string", "limit": "integer"},
    )

    def __init__(self, knowledge_base: list[Any]):
        self.knowledge_base = knowledge_base

    async def execute(self, query: str, limit: int = 5) -> ToolResult:
        query_tokens = _tokenize(query)
        scored = []
        for item in self.knowledge_base:
            item_tokens = _tokenize(f"{item.title} {item.snippet}")
            lexical = len(query_tokens & item_tokens) / max(len(query_tokens), 1)
            score = lexical + item.confidence * 0.25
            scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        results = [asdict(item) for _, item in scored[:limit]]
        return ToolResult(tool_id=self.spec.id, output=results, latency_ms=0)


def _tokenize(text: str) -> set[str]:
    return {token.lower() for token in re.findall(r"[A-Za-z0-9_]+", text)}

