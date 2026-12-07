"""Check that real encoders give 768-d vectors and rank an obvious match first."""

import math
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

from trialmatch_agent.encoders.protocols import DenseEncoder, Reranker
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.qdrant.collection import DENSE_SIZE

QUERY = "metformin for type 2 diabetes"
MATCHING_TRIAL = TrialText(
    title="Metformin for glycaemic control in adults with type 2 diabetes",
    body=(
        "Conditions: Type 2 Diabetes Mellitus\n"
        "Interventions: Metformin\n"
        "Adults with newly diagnosed type 2 diabetes take metformin for 24 weeks "
        "and we measure the change in HbA1c."
    ),
)
OTHER_TRIALS = (
    TrialText(
        title="Radiotherapy after lumpectomy for early breast cancer",
        body=(
            "Conditions: Breast Cancer\n"
            "Interventions: Whole-breast radiotherapy\n"
            "Women with stage I breast cancer receive radiotherapy after surgery."
        ),
    ),
    TrialText(
        title="Inhaled corticosteroids for persistent asthma in children",
        body=(
            "Conditions: Asthma\n"
            "Interventions: Budesonide\n"
            "Children aged 6 to 12 with persistent asthma use inhaled budesonide."
        ),
    ),
)


class EncoderCheckFailedError(AssertionError):
    """The encoders returned the wrong shape or ranked the obvious match lower."""


class EncoderCheck(BaseModel):
    """Scores for the matching trial (first) and the two others, in that order."""

    model_config = ConfigDict(frozen=True)

    cosine_similarities: list[float]
    rerank_scores: list[float]


def check_encoders(encoder: DenseEncoder, reranker: Reranker) -> EncoderCheck:
    """Embed one query and three trials; raise unless the matching trial wins."""
    trials = [MATCHING_TRIAL, *OTHER_TRIALS]
    [query_vector] = encoder.embed_queries([QUERY])
    trial_vectors = encoder.embed_trials(trials)

    sizes = {len(vector) for vector in [query_vector, *trial_vectors]}
    if sizes != {DENSE_SIZE} or len(trial_vectors) != len(trials):
        raise EncoderCheckFailedError(
            f"want {len(trials)} trial vectors of size {DENSE_SIZE}, got "
            f"{len(trial_vectors)} with sizes {sorted(sizes)}"
        )

    cosines = [_cosine(query_vector, vector) for vector in trial_vectors]
    rerank_scores = reranker.rerank(QUERY, [trial.as_text() for trial in trials])
    for name, scores in [("cosine", cosines), ("rerank", rerank_scores)]:
        if len(scores) != len(trials) or _index_of_max(scores) != 0:
            raise EncoderCheckFailedError(
                f"{name} scores do not put the matching trial first: {scores}"
            )
    return EncoderCheck(cosine_similarities=cosines, rerank_scores=rerank_scores)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return math.sumprod(a, b) / (math.hypot(*a) * math.hypot(*b))


def _index_of_max(scores: Sequence[float]) -> int:
    return max(range(len(scores)), key=scores.__getitem__)
