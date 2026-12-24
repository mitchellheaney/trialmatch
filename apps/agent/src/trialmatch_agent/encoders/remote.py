"""The MedCPT GPU class on Modal, called remotely as a DenseEncoder and a Reranker."""

from collections.abc import Sequence
from typing import Any

import modal

from trialmatch_agent.encoders.trial_text import TrialText

APP_NAME = "trialmatch-agent"
_CLASS_NAME = "Encoders"


class RemoteEncoders:
    """Modal's Encoders class as a DenseEncoder and a Reranker."""

    def __init__(self, encoders: Any = None) -> None:
        # Modal types a class instance's methods as plain attributes, so the
        # handle is Any. Inside the app, pass Encoders() so calls bind to the
        # app being run; elsewhere the default looks up the deployed app.
        if encoders is None:
            encoders = modal.Cls.from_name(APP_NAME, _CLASS_NAME)()
        self._encoders = encoders

    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        """One article vector per trial, computed on the GPU class."""
        vectors: list[list[float]] = self._encoders.embed_trials.remote(list(texts))
        return vectors

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """One query vector per query, computed on the GPU class."""
        vectors: list[list[float]] = self._encoders.embed_queries.remote(list(queries))
        return vectors

    async def warm(self) -> None:
        """Start a GPU container without waiting, so the next call skips the boot."""
        # embed_queries, not a dedicated method: the local agent looks up the
        # deployed app, which has only the methods of the last deploy.
        await self._encoders.embed_queries.spawn.aio(["warm"])

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        """One cross-encoder score per document, computed on the GPU class."""
        scores: list[float] = self._encoders.rerank.remote(query, list(documents))
        return scores
