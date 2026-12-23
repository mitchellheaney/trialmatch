import pytest

from trialmatch_agent.evals.trec.topics import (
    Grade,
    Judgment,
    MalformedQrelsError,
    Topic,
    judged_nct_ids,
    parse_qrels,
    parse_topics,
)

TOPICS = b"""<topics task="2021 TREC Clinical Trials">
<topic number="1">
A 19-year-old male came to clinic with some sexual concern.\r
He has a &quot;baby face&quot;.
</topic>
<topic number="2">
A 32-year-old woman comes to the hospital with vaginal spotting.
</topic>
</topics>
"""

QRELS = """1 0 NCT00000102 2
1 0 NCT00002814 1

2 0 NCT00002814 0
"""


def test_topics_are_parsed_with_the_given_year() -> None:
    # The 2022 file's task attribute says 2021, so the year comes from us.
    assert parse_topics(TOPICS, 2022) == [
        Topic(
            year=2022,
            number=1,
            note="A 19-year-old male came to clinic with some sexual concern.\n"
            'He has a "baby face".',
        ),
        Topic(
            year=2022,
            number=2,
            note="A 32-year-old woman comes to the hospital with vaginal spotting.",
        ),
    ]


def test_qrels_are_parsed_into_graded_judgments() -> None:
    assert parse_qrels(QRELS) == [
        Judgment(topic=1, nct_id="NCT00000102", grade=Grade.ELIGIBLE),
        Judgment(topic=1, nct_id="NCT00002814", grade=Grade.EXCLUDED),
        Judgment(topic=2, nct_id="NCT00002814", grade=Grade.NOT_RELEVANT),
    ]


@pytest.mark.parametrize(
    "line",
    [
        "1 0 NCT00000102",
        "1 0 NCT00000102 2 extra",
        "1 Q0 NCT00000102 2",
        "1 0 NCT123 2",
        "1 0 NCT00000102 3",
        "one 0 NCT00000102 2",
    ],
)
def test_malformed_qrels_line_is_rejected(line: str) -> None:
    with pytest.raises(MalformedQrelsError, match="line 2"):
        parse_qrels(f"1 0 NCT00002814 1\n{line}\n")


def test_judged_trials_are_counted_once_whatever_their_grade() -> None:
    assert judged_nct_ids(parse_qrels(QRELS)) == {"NCT00000102", "NCT00002814"}
