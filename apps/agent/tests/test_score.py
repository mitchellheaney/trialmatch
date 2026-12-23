import pytest

from trialmatch_agent.config import ScoreWeights
from trialmatch_agent.models import Criterion, CriterionType, CriterionVerdict, Verdict
from trialmatch_agent.score import is_disqualified, score

INC = CriterionType.INCLUSION
EXC = CriterionType.EXCLUSION
UNTYPED = CriterionType.UNKNOWN
MET = Verdict.MET
NOT_MET = Verdict.NOT_MET
UNKNOWN = Verdict.UNKNOWN

WEIGHTS = ScoreWeights(disqualified_penalty=10.0, unknown_penalty=0.01)
NO_UNKNOWN_PENALTY = ScoreWeights(disqualified_penalty=10.0, unknown_penalty=0.0)


def judged(
    *pairs: tuple[CriterionType, Verdict],
) -> tuple[list[Criterion], list[CriterionVerdict]]:
    criteria = [
        Criterion(type=t, index=i, text=f"Criterion {i}")
        for i, (t, _) in enumerate(pairs)
    ]
    verdicts = [
        CriterionVerdict(
            criterion_index=i,
            verdict=v,
            evidence_sentence_ids=[] if v is UNKNOWN else [0],
            evidence_quote=None if v is UNKNOWN else "quoted",
            rationale="Because.",
        )
        for i, (_, v) in enumerate(pairs)
    ]
    return criteria, verdicts


def scored(
    *pairs: tuple[CriterionType, Verdict], weights: ScoreWeights = WEIGHTS
) -> float:
    criteria, verdicts = judged(*pairs)
    return score(criteria, verdicts, weights)


def test_is_the_share_of_inclusion_criteria_met() -> None:
    pairs = [(INC, MET), (INC, MET), (INC, MET), (INC, UNKNOWN)]

    assert scored(*pairs, weights=NO_UNKNOWN_PENALTY) == pytest.approx(0.75)


def test_a_trial_without_inclusion_criteria_starts_from_zero() -> None:
    assert scored((EXC, NOT_MET), (EXC, NOT_MET)) == pytest.approx(0.0)


def test_an_exclusion_the_note_rules_out_costs_nothing() -> None:
    assert scored((INC, MET), (EXC, NOT_MET)) == pytest.approx(1.0)


def test_a_met_exclusion_costs_the_disqualified_penalty() -> None:
    assert scored((INC, MET), (EXC, MET)) == pytest.approx(1.0 - 10.0)


def test_a_failed_inclusion_costs_the_disqualified_penalty() -> None:
    assert scored((INC, MET), (INC, NOT_MET)) == pytest.approx(0.5 - 10.0)


def test_several_disqualifiers_cost_one_penalty() -> None:
    pairs = [(INC, MET), (INC, NOT_MET), (EXC, MET), (EXC, MET)]

    assert scored(*pairs) == pytest.approx(0.5 - 10.0)


def test_every_unknown_verdict_costs_the_unknown_penalty() -> None:
    pairs = [(INC, MET), (INC, UNKNOWN), (EXC, UNKNOWN), (UNTYPED, UNKNOWN)]

    assert scored(*pairs) == pytest.approx(0.5 - 3 * 0.01)


def test_a_criterion_from_no_section_counts_only_when_unknown() -> None:
    assert scored((INC, MET), (UNTYPED, MET), (UNTYPED, NOT_MET)) == pytest.approx(1.0)


def test_matches_verdicts_to_criteria_by_index_not_position() -> None:
    criteria, verdicts = judged((INC, MET), (EXC, NOT_MET))

    assert score(criteria, verdicts[::-1], WEIGHTS) == pytest.approx(1.0)


def test_a_disqualified_trial_ranks_below_a_qualified_one_with_many_unknowns() -> None:
    disqualified = scored(*[(INC, MET)] * 9, (INC, NOT_MET))
    qualified = scored((INC, MET), *[(INC, UNKNOWN)] * 30, *[(EXC, UNKNOWN)] * 30)

    assert qualified > disqualified


@pytest.mark.parametrize(
    ("pairs", "expected"),
    [
        ([(INC, MET), (EXC, NOT_MET)], False),
        ([(INC, UNKNOWN), (EXC, UNKNOWN), (UNTYPED, NOT_MET)], False),
        ([(INC, MET), (EXC, MET)], True),
        ([(INC, MET), (INC, NOT_MET)], True),
    ],
    ids=["qualifies", "only-unknowns", "met-exclusion", "failed-inclusion"],
)
def test_is_disqualified_by_a_met_exclusion_or_a_failed_inclusion(
    pairs: list[tuple[CriterionType, Verdict]], expected: bool
) -> None:
    assert is_disqualified(*judged(*pairs)) is expected
