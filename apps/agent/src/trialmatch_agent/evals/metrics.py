"""Score an eval run's rankings and verdicts against the TREC answer key.

TREC Clinical Trials conventions: nDCG uses linear gains (eligible 2,
excluded 1, not relevant 0), while precision@10 and reciprocal rank count
only eligible trials as relevant. Unjudged trials count as not relevant.

Each metric is a mean over the topics that succeeded and have at least one
relevant judgment for it; trec_eval also skips a topic with nothing to find.
A topic whose ranking is empty scores 0. Every TREC 2021 and 2022 topic has
eligible trials, so the skip matters only for hand-made tracks.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from statistics import mean

from pydantic import BaseModel, ConfigDict
from ranx import Qrels, Run, evaluate

from trialmatch_agent.evals.trec.topics import Grade, Judgment

TOP = 10


class FinalTrial(BaseModel):
    """One trial of a topic's final ranking, with the matcher's score and call."""

    model_config = ConfigDict(frozen=True)

    nct_id: str
    score: float
    # Not disqualified by any verdict, by the rule the matcher's score uses.
    predicted_eligible: bool


class TopicResult(BaseModel):
    """What the pipeline returned for one topic, or why it failed."""

    model_config = ConfigDict(frozen=True)

    topic: int
    # NCT ids, best first: the RRF candidates, the reranked top, and the
    # final ranking by score.
    retrieved: list[str] = []
    reranked: list[str] = []
    final: list[FinalTrial] = []
    timings_ms: dict[str, float] = {}
    error: str | None = None


class CheckerMetrics(BaseModel):
    """The checker's eligible-or-not call on judged final trials, ELIGIBLE positive.

    Counts only final trials TREC graded ELIGIBLE or EXCLUDED; a ratio with
    nothing to divide by is None.
    """

    model_config = ConfigDict(frozen=True)

    true_positives: int
    false_positives: int
    true_negatives: int
    false_negatives: int
    accuracy: float | None
    precision: float | None
    recall: float | None
    f1: float | None


class Metrics(BaseModel):
    """Every metric of one run, computed over the topics that succeeded."""

    model_config = ConfigDict(frozen=True)

    topics: int
    retrieval: dict[str, float | None]
    rerank: dict[str, float | None]
    final: dict[str, float | None]
    # Mean share of each topic's final top 10 that TREC judged at all, and
    # that it graded EXCLUDED.
    judged_at_10: float | None
    excluded_at_10: float | None
    checker: CheckerMetrics


def compute_metrics(
    results: Sequence[TopicResult], judgments: Iterable[Judgment]
) -> Metrics:
    """Score the results without an error against the judgments for their topics."""
    succeeded = [r for r in results if r.error is None]
    grades: dict[int, dict[str, Grade]] = {r.topic: {} for r in succeeded}
    for j in judgments:
        if j.topic in grades:
            grades[j.topic][j.nct_id] = j.grade
    graded = {
        topic: {nct_id: int(g) for nct_id, g in by_trial.items() if g > 0}
        for topic, by_trial in grades.items()
    }
    eligible = {
        topic: {nct_id: 1 for nct_id, g in by_trial.items() if g is Grade.ELIGIBLE}
        for topic, by_trial in grades.items()
    }

    retrieved = {r.topic: r.retrieved for r in succeeded}
    reranked = {r.topic: r.reranked for r in succeeded}
    final = {r.topic: [t.nct_id for t in r.final] for r in succeeded}
    return Metrics(
        topics=len(succeeded),
        retrieval=_mean_scores(
            retrieved, graded, {"recall@50": "recall@50", "ndcg@10": "ndcg@10"}
        )
        | _mean_scores(retrieved, eligible, {"p@10": "precision@10"}),
        rerank=_mean_scores(reranked, graded, {"ndcg@10": "ndcg@10"})
        | _mean_scores(reranked, eligible, {"p@10": "precision@10"}),
        final=_mean_scores(final, graded, {"ndcg@10": "ndcg@10"})
        | _mean_scores(final, eligible, {"p@10": "precision@10", "mrr": "mrr"}),
        judged_at_10=_share_of_top(final, grades, lambda g: g is not None),
        excluded_at_10=_share_of_top(final, grades, lambda g: g is Grade.EXCLUDED),
        checker=_checker(succeeded, grades),
    )


def _mean_scores(
    rankings: Mapping[int, Sequence[str]],
    qrels: Mapping[int, Mapping[str, int]],
    metrics: Mapping[str, str],
) -> dict[str, float | None]:
    topics = [t for t in rankings if qrels[t]]
    if not topics:
        return dict.fromkeys(metrics)
    # ranx rejects a Run in which every topic is empty, and an empty ranking
    # scores 0 on every metric here anyway, so only non-empty ones go to ranx.
    ranked = [t for t in topics if rankings[t]]
    totals = dict.fromkeys(metrics, 0.0)
    if ranked:
        names = list(metrics.values())
        scores = evaluate(
            Qrels({str(t): dict(qrels[t]) for t in ranked}),
            Run({str(t): _descending(rankings[t]) for t in ranked}),
            names,
            return_mean=False,
        )
        # With one metric, ranx returns its per-topic array instead of a dict.
        by_metric = scores if isinstance(scores, dict) else {names[0]: scores}
        totals = {name: float(sum(by_metric[m])) for name, m in metrics.items()}
    return {name: total / len(topics) for name, total in totals.items()}


def _descending(ranking: Sequence[str]) -> dict[str, float]:
    # Distinct scores, so ranx keeps our order instead of breaking ties itself.
    return {nct_id: float(len(ranking) - rank) for rank, nct_id in enumerate(ranking)}


def _share_of_top(
    rankings: Mapping[int, Sequence[str]],
    grades: Mapping[int, Mapping[str, Grade]],
    counts: Callable[[Grade | None], bool],
) -> float | None:
    shares = [
        sum(counts(grades[topic].get(nct_id)) for nct_id in top) / len(top)
        for topic, ranking in rankings.items()
        if (top := ranking[:TOP])
    ]
    return mean(shares) if shares else None


def _checker(
    results: Sequence[TopicResult], grades: Mapping[int, Mapping[str, Grade]]
) -> CheckerMetrics:
    calls = [
        (trial.predicted_eligible, grade is Grade.ELIGIBLE)
        for result in results
        for trial in result.final
        if (grade := grades[result.topic].get(trial.nct_id))
        in (Grade.ELIGIBLE, Grade.EXCLUDED)
    ]
    tp = sum(predicted and actual for predicted, actual in calls)
    fp = sum(predicted and not actual for predicted, actual in calls)
    fn = sum(actual and not predicted for predicted, actual in calls)
    tn = len(calls) - tp - fp - fn
    return CheckerMetrics(
        true_positives=tp,
        false_positives=fp,
        true_negatives=tn,
        false_negatives=fn,
        accuracy=_ratio(tp + tn, len(calls)),
        precision=_ratio(tp, tp + fp),
        recall=_ratio(tp, tp + fn),
        # 2PR / (P + R), written so it needs no None checks on P and R.
        f1=_ratio(2 * tp, 2 * tp + fp + fn),
    )


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None
