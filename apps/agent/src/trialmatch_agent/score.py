"""Rank a checked trial by how much of its eligibility the note shows it meets."""

from collections.abc import Sequence

from trialmatch_agent.config import ScoreWeights
from trialmatch_agent.models import Criterion, CriterionType, CriterionVerdict, Verdict


def score(
    criteria: Sequence[Criterion],
    verdicts: Sequence[CriterionVerdict],
    weights: ScoreWeights,
) -> float:
    """Share of inclusions met, minus penalties for disqualifiers and unknowns."""
    verdict_of = {v.criterion_index: v.verdict for v in verdicts}
    judged = [(c.type, verdict_of[c.index]) for c in criteria]

    inclusions = [v for t, v in judged if t is CriterionType.INCLUSION]
    met_share = (
        sum(v is Verdict.MET for v in inclusions) / len(inclusions)
        if inclusions
        else 0.0
    )
    unknowns = sum(v is Verdict.UNKNOWN for _, v in judged)

    return (
        met_share
        - (weights.disqualified_penalty if is_disqualified(criteria, verdicts) else 0.0)
        - weights.unknown_penalty * unknowns
    )


def is_disqualified(
    criteria: Sequence[Criterion], verdicts: Sequence[CriterionVerdict]
) -> bool:
    """Whether a verdict rules the patient out: a met exclusion or failed inclusion."""
    verdict_of = {v.criterion_index: v.verdict for v in verdicts}
    judged = [(c.type, verdict_of[c.index]) for c in criteria]
    # A failed inclusion rules the patient out as surely as a met exclusion:
    # a HER2-positive patient fails a trial that requires HER2-negative disease.
    return any(
        (t is CriterionType.EXCLUSION and v is Verdict.MET)
        or (t is CriterionType.INCLUSION and v is Verdict.NOT_MET)
        for t, v in judged
    )
