"""Lightweight memory retrieval for repeated agent runs."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class MemoryItem:
    title: str
    kind: str
    note: str
    tags: list[str]
    relevance: float = 0.0


class ProjectMemory:
    """A deterministic memory store for demo reliability."""

    def __init__(self):
        self.items = [
            MemoryItem(
                title="Presentation constraint",
                kind="requirement",
                note="The project must fit an 8-minute presentation: 5 minutes explaining and 3 minutes demoing.",
                tags=["presentation", "demo", "scope"],
            ),
            MemoryItem(
                title="Portfolio positioning",
                kind="requirement",
                note="The project should be simple enough for one week but strong enough for job interviews.",
                tags=["portfolio", "career", "scope"],
            ),
            MemoryItem(
                title="Agent framework reference",
                kind="architecture",
                note="Borrow production concepts from Mastra-like frameworks: workflow, tools, memory, traces, and evals.",
                tags=["agent", "workflow", "tool", "memory", "eval"],
            ),
            MemoryItem(
                title="Stability requirement",
                kind="risk",
                note="The demo should work without external APIs, network access, or model quota.",
                tags=["stability", "fallback", "offline"],
            ),
        ]

    def retrieve(self, query: str, limit: int = 3) -> dict[str, Any]:
        query_tokens = _tokenize(query)
        scored: list[tuple[float, MemoryItem]] = []
        for item in self.items:
            item_tokens = _tokenize(" ".join([item.title, item.kind, item.note, " ".join(item.tags)]))
            overlap = len(query_tokens & item_tokens) / max(len(query_tokens), 1)
            tag_bonus = 0.1 if query_tokens & set(item.tags) else 0.0
            scored.append((round(overlap + tag_bonus, 2), item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        used_items = []
        for relevance, item in scored[:limit]:
            data = asdict(item)
            data["relevance"] = relevance
            used_items.append(data)
        return {
            "store": "project-memory",
            "strategy": "lexical-overlap",
            "used_items": used_items,
        }


def _tokenize(text: str) -> set[str]:
    return {token.lower() for token in re.findall(r"[A-Za-z0-9_]+", text)}

