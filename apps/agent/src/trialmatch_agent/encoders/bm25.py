"""BM25 sparse vectors for trials and queries, from fastembed's Qdrant/bm25 on CPU."""

from collections.abc import Iterable, Sequence
from functools import cache
from pathlib import Path

from fastembed import SparseEmbedding, SparseTextEmbedding
from qdrant_client import models as qm

from trialmatch_agent.encoders.model_downloads import download_pinned_model
from trialmatch_agent.encoders.pinned_models import BM25
from trialmatch_agent.encoders.trial_text import TrialText


class Bm25Encoder:
    """BM25 term weights for the `bm25` vector; Qdrant applies the IDF itself."""

    def __init__(self, model_dir: Path) -> None:
        self._model = SparseTextEmbedding(
            BM25.repo_id, specific_model_path=str(model_dir)
        )

    def embed_trials(self, texts: Sequence[TrialText]) -> list[qm.SparseVector]:
        """One document vector per trial, in order: saturated term frequencies."""
        return _to_qdrant(self._model.embed([text.as_text() for text in texts]))

    def embed_queries(self, queries: Sequence[str]) -> list[qm.SparseVector]:
        """One query vector per query, in order: every distinct term weighs 1."""
        return _to_qdrant(self._model.query_embed(list(queries)))


@cache
def pinned_bm25() -> Bm25Encoder:
    """The BM25 encoder at its pinned revision, downloaded once and reused."""
    return Bm25Encoder(download_pinned_model(BM25))


def _to_qdrant(embeddings: Iterable[SparseEmbedding]) -> list[qm.SparseVector]:
    return [
        qm.SparseVector(
            indices=embedding.indices.tolist(),
            values=embedding.values.astype(float).tolist(),
        )
        for embedding in embeddings
    ]
