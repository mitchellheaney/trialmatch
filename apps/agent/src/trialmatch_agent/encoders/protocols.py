"""Typed interfaces for the encoders, so pipeline steps can take a fake."""

from collections.abc import Sequence
from typing import Protocol

from qdrant_client import models as qm

from trialmatch_agent.encoders.trial_text import TrialText


class DenseEncoder(Protocol):
    """Turns trials and search queries into 768-d MedCPT vectors."""

    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        """One article vector per trial, in input order."""
        ...

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """One query vector per query, in input order."""
        ...


class SparseEncoder(Protocol):
    """Turns trials and search queries into BM25 sparse vectors."""

    def embed_trials(self, texts: Sequence[TrialText]) -> list[qm.SparseVector]:
        """One document vector per trial, in input order."""
        ...

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        """One query vector per query, in input order."""
        ...


class Reranker(Protocol):
    """Scores how well each document matches a query."""

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        """One score per document, in input order; higher is a better match."""
        ...
