import math

import pytest

from trialmatch_agent.evals.metrics import FinalTrial, TopicResult, compute_metrics
from trialmatch_agent.evals.trec.topics import Grade, Judgment

A, B, C, D, E, X = (f"NCT{n:08d}" for n in range(1, 7))

# Topic 1: A and D eligible, B excluded, C not relevant, X unjudged.
# Topic 2: E eligible.
JUDGMENTS = [
    Judgment(topic=1, nct_id=A, grade=Grade.ELIGIBLE),
    Judgment(topic=1, nct_id=B, grade=Grade.EXCLUDED),
    Judgment(topic=1, nct_id=C, grade=Grade.NOT_RELEVANT),
    Judgment(topic=1, nct_id=D, grade=Grade.ELIGIBLE),
    Judgment(topic=2, nct_id=E, grade=Grade.ELIGIBLE),
    # Judged for a topic this run did not include, so ignored.
    Judgment(topic=3, nct_id=X, grade=Grade.ELIGIBLE),
]


def final(*trials: tuple[str, bool]) -> list[FinalTrial]:
    return [
        FinalTrial(nct_id=nct_id, score=float(-i), predicted_eligible=eligible)
        for i, (nct_id, eligible) in enumerate(trials)
    ]


RESULTS = [
    TopicResult(
        topic=1,
        retrieved=[B, A, X, C],
        reranked=[A, B],
        final=final((X, True), (A, True), (B, True)),
    ),
    TopicResult(topic=2, retrieved=[E], reranked=[E], final=final((E, False))),
    # A failed topic is left out of every metric.
    TopicResult(topic=3, error="NoteParseError: refused"),
]


def test_scores_each_stage_against_the_trec_conventions() -> None:
    metrics = compute_metrics(RESULTS, JUDGMENTS)

    # Topic 1 retrieved gains 1, 2, 0, 0 against an ideal 2, 2, 1, with
    # linear gains: (1 + 2/log2(3)) / (2 + 2/log2(3) + 1/log2(4)).
    topic_1_ndcg = (1 + 2 / math.log2(3)) / (2 + 2 / math.log2(3) + 0.5)
    assert topic_1_ndcg == pytest.approx(0.60126, abs=1e-5)
    assert metrics.topics == 2
    assert metrics.retrieval == pytest.approx(
        {
            "recall@50": (2 / 3 + 1) / 2,
            "ndcg@10": (topic_1_ndcg + 1) / 2,
            # Only eligible trials count, out of 10 slots.
            "p@10": (1 / 10 + 1 / 10) / 2,
        }
    )
    # Topic 1 reranked gains 2, 1 against the ideal 2, 2, 1.
    rerank_ndcg = (2 + 1 / math.log2(3)) / (2 + 2 / math.log2(3) + 0.5)
    assert metrics.rerank == pytest.approx(
        {"ndcg@10": (rerank_ndcg + 1) / 2, "p@10": 0.1}
    )
    # Topic 1's first eligible trial is second in the final ranking.
    assert metrics.final["mrr"] == pytest.approx((1 / 2 + 1) / 2)


def test_reports_how_much_of_the_final_top_10_trec_judged() -> None:
    metrics = compute_metrics(RESULTS, JUDGMENTS)

    assert metrics.judged_at_10 == pytest.approx((2 / 3 + 1) / 2)
    assert metrics.excluded_at_10 == pytest.approx((1 / 3 + 0) / 2)


def test_scores_the_checker_on_judged_final_trials_only() -> None:
    checker = compute_metrics(RESULTS, JUDGMENTS).checker

    # A: eligible, called eligible. B: excluded, called eligible. E: eligible,
    # called ineligible. X is unjudged, so it does not count.
    assert (
        checker.true_positives,
        checker.false_positives,
        checker.true_negatives,
        checker.false_negatives,
    ) == (1, 1, 0, 1)
    assert checker.accuracy == pytest.approx(1 / 3)
    assert checker.precision == pytest.approx(1 / 2)
    assert checker.recall == pytest.approx(1 / 2)
    assert checker.f1 == pytest.approx(1 / 2)


def test_an_empty_ranking_scores_zero_even_when_every_ranking_is_empty() -> None:
    metrics = compute_metrics([TopicResult(topic=2)], JUDGMENTS)

    assert metrics.retrieval == {"recall@50": 0.0, "ndcg@10": 0.0, "p@10": 0.0}
    assert metrics.judged_at_10 is None
    assert metrics.checker.accuracy is None


def test_a_topic_with_nothing_relevant_is_left_out_of_the_mean() -> None:
    only_irrelevant = [Judgment(topic=1, nct_id=C, grade=Grade.NOT_RELEVANT)]
    results = [TopicResult(topic=1, retrieved=[C], reranked=[C])]

    metrics = compute_metrics(results, only_irrelevant)

    assert metrics.retrieval == {"recall@50": None, "ndcg@10": None, "p@10": None}
    assert metrics.judged_at_10 is None


def test_a_run_where_every_topic_failed_has_no_scores() -> None:
    metrics = compute_metrics([RESULTS[2]], JUDGMENTS)

    assert metrics.topics == 0
    assert metrics.final == {"ndcg@10": None, "p@10": None, "mrr": None}
    assert metrics.checker.f1 is None
