import zlib
from collections.abc import Sequence

import pytest

from trialmatch_agent.encoders.smoke_check import (
    EncoderCheckFailedError,
    check_encoders,
)
from trialmatch_agent.encoders.trial_text import TrialText


class KeywordEncoder:
    """Fake MedCPT: vectors count words hashed into buckets; rerank counts overlap."""

    def __init__(self, size: int = 768) -> None:
        self.size = size

    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        return [self._vector(text.as_text()) for text in texts]

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        return [self._vector(query) for query in queries]

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        words = set(query.lower().split())
        return [float(len(words & set(doc.lower().split()))) for doc in documents]

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.size
        for word in text.lower().split():
            vector[zlib.crc32(word.encode()) % self.size] += 1.0
        return vector


class ReversedTrialsEncoder(KeywordEncoder):
    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        return super().embed_trials(texts)[::-1]


class ReversedRerankEncoder(KeywordEncoder):
    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        return [-score for score in super().rerank(query, documents)]


def test_passes_when_the_matching_trial_ranks_first() -> None:
    encoder = KeywordEncoder()

    check = check_encoders(encoder, encoder)

    assert len(check.cosine_similarities) == 3
    assert check.cosine_similarities[0] == max(check.cosine_similarities)
    assert check.rerank_scores[0] == max(check.rerank_scores)


@pytest.mark.parametrize(
    "encoder",
    [KeywordEncoder(size=384), ReversedTrialsEncoder(), ReversedRerankEncoder()],
    ids=["wrong-size", "dense-misranks", "rerank-misranks"],
)
def test_fails_on_wrong_size_or_ranking(encoder: KeywordEncoder) -> None:
    with pytest.raises(EncoderCheckFailedError):
        check_encoders(encoder, encoder)
