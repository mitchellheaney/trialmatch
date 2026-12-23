"""Save an eval run to Postgres and compare it with the last comparable run on main.

    EVAL_DATABASE_URL=... uv run python -m trialmatch_agent.evals.record \\
        .cache/evals/<run_id>.json --ref main

Prints the comparison as Markdown, for a GitHub job summary.
"""

import argparse
import os
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, NamedTuple

import psycopg
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict

from trialmatch_agent.evals.harness import EvalRun, summary

# Runs of main's code are the baselines every other run is compared with.
BASELINE_REF = "main"
_HISTORY = 5


class RecordedRun(BaseModel):
    """A run as stored: the run plus where its code and its logs came from."""

    model_config = ConfigDict(frozen=True)

    git_ref: str
    run_url: str | None
    run: EvalRun


class _Row(NamedTuple):
    label: str
    value: Callable[[EvalRun], float | None]
    higher_is_better: bool
    digits: int = 3


_ROWS = [
    _Row(
        label="retrieval recall@50",
        value=lambda r: r.metrics.retrieval.get("recall@50"),
        higher_is_better=True,
    ),
    _Row(
        label="retrieval nDCG@10",
        value=lambda r: r.metrics.retrieval.get("ndcg@10"),
        higher_is_better=True,
    ),
    _Row(
        label="rerank nDCG@10",
        value=lambda r: r.metrics.rerank.get("ndcg@10"),
        higher_is_better=True,
    ),
    _Row(
        label="final nDCG@10",
        value=lambda r: r.metrics.final.get("ndcg@10"),
        higher_is_better=True,
    ),
    _Row(
        label="final P@10",
        value=lambda r: r.metrics.final.get("p@10"),
        higher_is_better=True,
    ),
    _Row(
        label="final MRR",
        value=lambda r: r.metrics.final.get("mrr"),
        higher_is_better=True,
    ),
    _Row(
        label="excluded@10",
        value=lambda r: r.metrics.excluded_at_10,
        higher_is_better=False,
    ),
    _Row(
        label="checker precision",
        value=lambda r: r.metrics.checker.precision,
        higher_is_better=True,
    ),
    _Row(
        label="checker recall",
        value=lambda r: r.metrics.checker.recall,
        higher_is_better=True,
    ),
    _Row(
        label="checker F1",
        value=lambda r: r.metrics.checker.f1,
        higher_is_better=True,
    ),
    _Row(
        label="Claude list cost ($)",
        value=lambda r: r.cost.list_usd,
        higher_is_better=False,
        digits=4,
    ),
    _Row(
        label="wall time (s)",
        value=lambda r: r.wall_ms / 1000,
        higher_is_better=False,
        digits=1,
    ),
    _Row(
        label="failed topics",
        value=lambda r: len(r.failures),
        higher_is_better=False,
        digits=0,
    ),
]


def comparison(
    current: RecordedRun, baseline: RecordedRun | None, history: Sequence[RecordedRun]
) -> str:
    """The run's metrics next to the baseline's, and the recent comparable runs."""
    run = current.run
    cost = run.cost
    lines = [
        f"## TREC {run.config.year} eval: {len(run.config.topics)} topics",
        "",
        f"Run `{run.run_id}` of `{current.git_ref}` at {_sha(run.git_sha)}. "
        f"Claude billed ${cost.billed_usd:.4f}; "
        f"{cost.cache_misses} of {cost.cache_hits + cost.cache_misses} answers "
        "were fresh. Fresh answers make the metrics noisy; with every answer "
        "cached, a change comes from the code.",
        "",
    ]
    if baseline is None:
        lines += [f"No earlier run of this config on `{BASELINE_REF}` to compare with."]
    else:
        base = baseline.run
        lines += [
            f"Compared with `{base.run_id}` on `{BASELINE_REF}` at "
            f"{_sha(base.git_sha)} ({base.started_at:%Y-%m-%d}).",
            "",
            f"| metric | {BASELINE_REF} | this run | change |",
            "| --- | ---: | ---: | --- |",
        ]
        lines += [
            f"| {row.label} | {_format(row.value(base), row.digits)} "
            f"| {_format(row.value(run), row.digits)} "
            f"| {_change(row, row.value(base), row.value(run))} |"
            for row in _ROWS
        ]
    lines += [
        "",
        "### Recent runs of this config",
        "",
        "| run | ref | commit | final nDCG@10 | final P@10 | checker F1 | billed |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    lines += [
        f"| {_link(r)} | `{r.git_ref}` | {_sha(r.run.git_sha)} "
        f"| {_format(r.run.metrics.final.get('ndcg@10'), 3)} "
        f"| {_format(r.run.metrics.final.get('p@10'), 3)} "
        f"| {_format(r.run.metrics.checker.f1, 3)} "
        f"| ${r.run.cost.billed_usd:.4f} |"
        for r in history
    ]
    lines += [
        "",
        "<details><summary>Full summary</summary>",
        "",
        "```",
        summary(run),
        "```",
        "",
        "</details>",
    ]
    return "\n".join(lines)


def record(conn: psycopg.Connection[Any], current: RecordedRun) -> str:
    """Save the run (a second save of it is a no-op) and return its comparison."""
    run = current.run
    config = Jsonb(_comparable_config(run))
    conn.execute(
        """
        insert into private.eval_runs
            (run_id, started_at, git_ref, git_sha, run_url, run)
        values (%s, %s, %s, %s, %s, %s)
        on conflict (run_id) do nothing
        """,
        (
            run.run_id,
            run.started_at,
            current.git_ref,
            run.git_sha,
            current.run_url,
            Jsonb(run.model_dump(mode="json")),
        ),
    )
    baseline = _fetch(
        conn,
        f"""
        {_SELECT}
        where git_ref = %s and run_id <> %s and started_at < %s and {_SAME_CONFIG}
        order by started_at desc
        limit 1
        """,
        (BASELINE_REF, run.run_id, run.started_at, config),
    )
    history = _fetch(
        conn,
        f"""
        {_SELECT}
        where {_SAME_CONFIG} and started_at <= %s
        order by started_at desc
        limit %s
        """,
        (config, run.started_at, _HISTORY),
    )
    return comparison(current, baseline[0] if baseline else None, history)


_SELECT = "select git_ref, run_url, run from private.eval_runs"
# Runs are comparable when every setting that shapes a result matches; whether
# the cache was bypassed and how many topics ran at once do not.
_SAME_CONFIG = "(run -> 'config') - 'refresh' - 'concurrency' = %s"


def _comparable_config(run: EvalRun) -> dict[str, Any]:
    return run.config.model_dump(mode="json", exclude={"refresh", "concurrency"})


def _fetch(
    conn: psycopg.Connection[Any], query: str, params: Sequence[object]
) -> list[RecordedRun]:
    return [
        RecordedRun(git_ref=git_ref, run_url=run_url, run=EvalRun.model_validate(run))
        for git_ref, run_url, run in conn.execute(query, params).fetchall()
    ]


def _change(row: _Row, before: float | None, after: float | None) -> str:
    if before is None or after is None:
        return ""
    delta = after - before
    if round(delta, row.digits) == 0:
        return "same"
    better = (delta > 0) == row.higher_is_better
    return f"{delta:+.{row.digits}f} {'better' if better else '**worse**'}"


def _format(value: float | None, digits: int) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def _sha(git_sha: str | None) -> str:
    return "`unknown`" if git_sha is None else f"`{git_sha[:7]}`"


def _link(r: RecordedRun) -> str:
    return f"[{r.run.run_id}]({r.run_url})" if r.run_url else f"`{r.run.run_id}`"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Save an eval run and compare it with main."
    )
    parser.add_argument("run_json", type=Path, help="an EvalRun saved by eval_trec")
    parser.add_argument(
        "--ref", required=True, help="the branch the run's code came from"
    )
    parser.add_argument("--run-url", help="the CI run that produced it")
    args = parser.parse_args()
    current = RecordedRun(
        git_ref=args.ref,
        run_url=args.run_url,
        run=EvalRun.model_validate_json(args.run_json.read_text()),
    )
    # The Supabase pooler in transaction mode rejects prepared statements.
    with psycopg.connect(
        os.environ["EVAL_DATABASE_URL"], prepare_threshold=None
    ) as conn:
        print(record(conn, current))


if __name__ == "__main__":
    main()
