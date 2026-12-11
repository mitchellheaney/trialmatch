"""Reranking: the retrieved candidates rescored by the MedCPT cross-encoder."""

from collections.abc import Sequence

from trialmatch_agent.encoders.protocols import Reranker
from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.models import PatientProfile, Trial

TOP_TRIALS = 10


def rerank(
    reranker: Reranker, profile: PatientProfile, trials: Sequence[Trial]
) -> list[Trial]:
    """The TOP_TRIALS best trials, best first, each scored by its best query."""
    if not trials:
        return []
    documents = [TrialText.from_trial(t).as_text() for t in trials]
    scores = [reranker.rerank(query, documents) for query in profile.search_queries]
    # Max, not mean: each query covers one facet of the patient, so a trial
    # that matches one facet strongly is not diluted by the facets it ignores.
    best = [max(per_trial) for per_trial in zip(*scores, strict=True)]
    # sorted stays stable with reverse=True, so ties keep their retrieval order.
    order = sorted(range(len(trials)), key=lambda i: best[i], reverse=True)
    return [trials[i] for i in order[:TOP_TRIALS]]
