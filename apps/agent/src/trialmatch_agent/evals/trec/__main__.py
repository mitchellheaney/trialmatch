"""Print the TREC topics and answer keys: uv run python -m trialmatch_agent.evals.trec.

No arguments: a summary per year. A year: each topic's grade counts. A year
and a topic number: that patient note, then its judged trials by grade.
"""

import argparse
import textwrap
from collections import Counter
from pathlib import Path

from trialmatch_agent.evals.trec.files import TRACKS, make_download_client
from trialmatch_agent.evals.trec.topics import Grade, Track, judged_nct_ids, load_track

CACHE_DIR = Path(__file__).resolve().parents[4] / ".cache" / "trec"
_PREVIEW_CHARS = 70


def main() -> None:
    """Parse the arguments and print the requested view."""
    parser = argparse.ArgumentParser(prog="python -m trialmatch_agent.evals.trec")
    parser.add_argument("year", type=int, nargs="?", choices=sorted(TRACKS))
    parser.add_argument("topic", type=int, nargs="?")
    args = parser.parse_args()

    with make_download_client() as client:
        years = [args.year] if args.year else sorted(TRACKS)
        tracks = [load_track(year, CACHE_DIR, client) for year in years]

    if args.year is None:
        for track in tracks:
            _print_summary(track)
    elif args.topic is None:
        _print_topics(tracks[0])
    else:
        _print_topic(tracks[0], args.topic, parser)


def _print_summary(track: Track) -> None:
    grades = Counter(judgment.grade for judgment in track.judgments)
    print(
        f"{track.year}: {len(track.topics)} topics, "
        f"{len(track.judgments)} judgments of "
        f"{len(judged_nct_ids(track.judgments))} trials ("
        + ", ".join(f"{grades[grade]} {grade.name.lower()}" for grade in _BEST_FIRST)
        + ")"
    )


def _print_topics(track: Track) -> None:
    grades = Counter((j.topic, j.grade) for j in track.judgments)
    print(f"topic  {'eligible':>8}  {'excluded':>8}  {'not_rel':>8}  note")
    for topic in track.topics:
        counts = "  ".join(f"{grades[(topic.number, g)]:>8}" for g in _BEST_FIRST)
        preview = topic.note.replace("\n", " ")[:_PREVIEW_CHARS]
        print(f"{topic.number:>5}  {counts}  {preview}")


def _print_topic(track: Track, number: int, parser: argparse.ArgumentParser) -> None:
    topic = next((t for t in track.topics if t.number == number), None)
    if topic is None:
        parser.error(f"{track.year} has topics 1 to {len(track.topics)}")
    print(f"{track.year} topic {number}\n\n{topic.note}\n")
    for grade in _BEST_FIRST:
        nct_ids = sorted(
            j.nct_id for j in track.judgments if j.topic == number and j.grade is grade
        )
        print(f"{grade.name.lower()} ({len(nct_ids)})")
        print(textwrap.fill(" ".join(nct_ids), width=_PREVIEW_CHARS + 18) + "\n")


_BEST_FIRST = (Grade.ELIGIBLE, Grade.EXCLUDED, Grade.NOT_RELEVANT)


if __name__ == "__main__":
    main()
