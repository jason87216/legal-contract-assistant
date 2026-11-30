"""Replaceable statute retrieval adapters for the review workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .statute_lookup import StatuteLookupService
from .statute_tools import StatuteRetrievalTool


class StatuteRetriever(Protocol):
    def retrieve_candidate_articles(
        self,
        contract_text: str,
        contract_mode: str | None = None,
        limit: int = 12,
    ) -> dict[str, Any]:
        """Return candidate statute articles for a contract review request."""


@dataclass(frozen=True)
class CacheStatuteRetriever:
    lookup_service: StatuteLookupService

    def retrieve_candidate_articles(
        self,
        contract_text: str,
        contract_mode: str | None = None,
        limit: int = 12,
    ) -> dict[str, Any]:
        return StatuteRetrievalTool(self.lookup_service).retrieve_candidate_articles(
            contract_text,
            contract_mode=contract_mode,
            limit=limit,
        )


def make_statute_retriever(
    retrieval_mode: str,
    lookup_service: StatuteLookupService,
) -> StatuteRetriever:
    normalized = retrieval_mode.strip().lower().replace("-", "_")
    if normalized == "standard":
        return CacheStatuteRetriever(lookup_service)
    if normalized == "rag_demo":
        from .rag_demo import RagDemoStatuteRetriever

        return RagDemoStatuteRetriever()
    raise ValueError("Unsupported retrieval mode")
