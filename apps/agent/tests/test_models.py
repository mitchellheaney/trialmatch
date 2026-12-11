import datetime
from typing import Any

import pytest
from pydantic import ValidationError

from trialmatch_agent.models import (
    Age,
    CriterionVerdict,
    PatientProfile,
    PatientSex,
    Trial,
    TrialSex,
    Verdict,
)


def make_trial(**overrides: Any) -> Trial:
    fields: dict[str, Any] = {
        "nct_id": "NCT01234567",
        "title": "Metformin in early breast cancer",
        "conditions": ["Breast Cancer"],
        "interventions": ["Metformin"],
        "summary": "A randomised trial of metformin.",
        "eligibility_text": "Inclusion Criteria:\n* Age 18 or over",
        "min_age_years": 18.0,
        "max_age_years": None,
        "sex": TrialSex.FEMALE,
        "status": "RECRUITING",
        "last_updated": datetime.date(2026, 1, 15),
    }
    return Trial.model_validate(fields | overrides)


def test_content_hash_is_stable_for_equal_content() -> None:
    assert make_trial().content_hash == make_trial().content_hash


@pytest.mark.parametrize(
    "change",
    [
        {"eligibility_text": "Inclusion Criteria:\n* Age 21 or over"},
        {"min_age_years": 21.0},
        {"sex": TrialSex.ALL},
        {"conditions": ["Breast Cancer", "Obesity"]},
    ],
)
def test_content_hash_changes_with_indexed_or_filter_fields(
    change: dict[str, Any],
) -> None:
    assert make_trial(**change).content_hash != make_trial().content_hash


@pytest.mark.parametrize(
    "change",
    [
        {"last_updated": datetime.date(2026, 6, 1)},
        {"status": "NOT_YET_RECRUITING"},
    ],
)
def test_content_hash_ignores_status_and_last_updated(change: dict[str, Any]) -> None:
    assert make_trial(**change).content_hash == make_trial().content_hash


def test_content_hash_survives_dump_and_validate_round_trip() -> None:
    trial = make_trial()

    dumped = trial.model_dump()
    restored = Trial.model_validate(dumped)

    assert dumped["content_hash"] == trial.content_hash
    assert restored == trial
    assert restored.content_hash == trial.content_hash


@pytest.mark.parametrize("nct_id", ["NCT123", "nct01234567", "NCT012345678"])
def test_nct_id_rejects_malformed_ids(nct_id: str) -> None:
    with pytest.raises(ValidationError):
        make_trial(nct_id=nct_id)


def test_nct_id_accepts_well_formed_id() -> None:
    assert make_trial(nct_id="NCT01234567").nct_id == "NCT01234567"


@pytest.mark.parametrize(
    "evidence",
    [
        {},
        {"evidence_quote": "   ", "evidence_sentence_ids": [3]},
        {"evidence_quote": "HbA1c 8.2%", "evidence_sentence_ids": []},
    ],
    ids=["no-evidence", "blank-quote", "no-sentence-ids"],
)
@pytest.mark.parametrize("verdict", [Verdict.MET, Verdict.NOT_MET])
def test_decisive_verdict_without_evidence_is_rejected(
    verdict: Verdict, evidence: dict[str, Any]
) -> None:
    with pytest.raises(ValidationError):
        CriterionVerdict.model_validate(
            {"criterion_index": 0, "verdict": verdict, "rationale": "r"} | evidence
        )


def test_decisive_verdict_with_evidence_is_valid() -> None:
    verdict = CriterionVerdict(
        criterion_index=0,
        verdict=Verdict.MET,
        evidence_sentence_ids=[3],
        evidence_quote="HbA1c 8.2%",
        rationale="HbA1c is above the 7% threshold.",
    )

    assert verdict.verdict is Verdict.MET


def test_unknown_verdict_needs_no_evidence() -> None:
    verdict = CriterionVerdict(
        criterion_index=2, verdict=Verdict.UNKNOWN, rationale="Not mentioned."
    )

    assert verdict.evidence_quote is None
    assert verdict.evidence_sentence_ids == []


def stated(years: int = 0, months: int = 0, weeks: int = 0, days: int = 0) -> Any:
    return {"years": years, "months": months, "weeks": weeks, "days": days}


def make_profile(**overrides: Any) -> PatientProfile:
    fields: dict[str, Any] = {
        "stated_age": stated(years=54),
        "sex": "FEMALE",
        "conditions": ["Type 2 diabetes"],
        "key_findings": ["HbA1c 8.2%"],
        "search_queries": ["type 2 diabetes", "metformin", "HbA1c"],
    }
    return PatientProfile.model_validate(fields | overrides)


@pytest.mark.parametrize("count", [3, 5])
def test_profile_accepts_three_to_five_queries(count: int) -> None:
    queries = [f"query {i}" for i in range(count)]

    assert make_profile(search_queries=queries).search_queries == queries


@pytest.mark.parametrize("count", [2, 6])
def test_profile_rejects_query_count_outside_three_to_five(count: int) -> None:
    with pytest.raises(ValidationError):
        make_profile(search_queries=[f"query {i}" for i in range(count)])


def test_patient_sex_cannot_be_all() -> None:
    with pytest.raises(ValidationError):
        make_profile(sex="ALL")


def test_patient_sex_may_be_unknown() -> None:
    assert make_profile(sex=None).sex is None


def test_patient_sex_may_be_other() -> None:
    assert make_profile(sex="OTHER").sex is PatientSex.OTHER


@pytest.mark.parametrize(
    ("stated_age", "months", "age", "years"),
    [
        (stated(years=58), 696, Age(58, 0), 58.0),
        (stated(years=2, months=3), 27, Age(2, 3), 2.25),
        (stated(months=18), 18, Age(1, 6), 1.5),
        (stated(weeks=6), 1, Age(0, 1), 1 / 12),
        (stated(days=10), 0, Age(0, 0), 0.0),
        (stated(), 0, Age(0, 0), 0.0),
    ],
    ids=["years", "years-and-months", "months", "weeks", "days", "newborn"],
)
def test_profile_converts_the_stated_age(
    stated_age: Any, months: int, age: Age, years: float
) -> None:
    profile = make_profile(stated_age=stated_age)

    assert profile.age_months == months
    assert profile.age == age
    assert profile.age_years == pytest.approx(years)


def test_profile_age_is_none_when_the_note_gives_none() -> None:
    profile = make_profile(stated_age=None)

    assert profile.age_months is None
    assert profile.age is None
    assert profile.age_years is None


@pytest.mark.parametrize(
    "stated_age",
    [stated(years=-1), stated(years=150, months=1), stated() | {"years": 58.5}],
    ids=["negative", "over-150-years", "fractional"],
)
def test_profile_rejects_an_impossible_age(stated_age: Any) -> None:
    with pytest.raises(ValidationError):
        make_profile(stated_age=stated_age)
