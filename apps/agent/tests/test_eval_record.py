import datetime

from trialmatch_agent.evals.harness import Cost, EvalConfig, EvalRun
from trialmatch_agent.evals.metrics import CheckerMetrics, Metrics
from trialmatch_agent.evals.record import RecordedRun, comparison

CONFIG = EvalConfig(
    year=2021,
    topics=list(range(1, 11)),
    models={"parse_note": "claude-opus-5-5"},
    candidates=50,
    top_trials=10,
    collection="trials_test",
    refresh=False,
    concurrency=2,
)


def recorded(
    run_id: str,
    *,
    ndcg: float,
    list_usd: float,
    git_ref: str = "main",
    run_url: str | None = None,
) -> RecordedRun:
    run = EvalRun(
        run_id=run_id,
        started_at=datetime.datetime(2026, 12, 23, tzinfo=datetime.UTC),
        git_sha="0123456789abcdef",
        config=CONFIG,
        metrics=Metrics(
            topics=10,
            retrieval={"recall@50": 0.25, "ndcg@10": 0.6},
            rerank={"ndcg@10": 0.6},
            final={"ndcg@10": ndcg, "p@10": 0.4, "mrr": 0.8},
            judged_at_10=0.9,
            excluded_at_10=0.3,
            checker=CheckerMetrics(
                true_positives=3,
                false_positives=1,
                true_negatives=4,
                false_negatives=1,
                accuracy=0.778,
                precision=0.75,
                recall=0.75,
                f1=0.75,
            ),
        ),
        cost=Cost(
            list_usd=list_usd,
            billed_usd=0.0,
            tokens={},
            cache_hits=112,
            cache_misses=0,
        ),
        wall_ms=60_000,
        stage_ms={},
        failures=[],
        topics=[],
    )
    return RecordedRun(git_ref=git_ref, run_url=run_url, run=run)


def row(markdown: str, label: str) -> str:
    return next(
        line for line in markdown.splitlines() if line.startswith(f"| {label} |")
    )


def test_first_run_of_a_config_says_there_is_no_baseline() -> None:
    current = recorded("new", ndcg=0.6, list_usd=0.26, git_ref="feat/x")

    report = comparison(current, None, [current])

    assert "No earlier run of this config on `main`" in report
    assert "| metric |" not in report


def test_marks_each_change_better_or_worse_by_the_metric_direction() -> None:
    baseline = recorded("base", ndcg=0.6, list_usd=0.30)
    current = recorded("new", ndcg=0.5, list_usd=0.26, git_ref="feat/x")

    report = comparison(current, baseline, [current, baseline])

    assert row(report, "final nDCG@10") == (
        "| final nDCG@10 | 0.600 | 0.500 | -0.100 **worse** |"
    )
    assert row(report, "Claude list cost ($)").endswith("| -0.0400 better |")
    assert row(report, "checker F1").endswith("| same |")


def test_history_links_runs_recorded_by_ci() -> None:
    from_ci = recorded("ci", ndcg=0.6, list_usd=0.26, run_url="https://ci/run/1")
    local = recorded("local", ndcg=0.6, list_usd=0.26, git_ref="feat/x")

    report = comparison(local, from_ci, [local, from_ci])

    assert "| [ci](https://ci/run/1) | `main` | `0123456` |" in report
    assert "| `local` | `feat/x` | `0123456` |" in report
