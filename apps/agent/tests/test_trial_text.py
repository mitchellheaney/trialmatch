import datetime
from typing import Any

from trialmatch_agent.encoders.trial_text import TrialText
from trialmatch_agent.models import Trial, TrialSex


def make_trial(**overrides: Any) -> Trial:
    fields: dict[str, Any] = {
        "nct_id": "NCT01234567",
        "title": "Metformin in early breast cancer",
        "conditions": ["Breast Cancer", "Carcinoma, Ductal"],
        "interventions": ["Metformin", "Placebo"],
        "summary": "A randomised trial of metformin after surgery.",
        "eligibility_text": "Inclusion Criteria:\n* ECOG performance status 0-1",
        "min_age_years": 18.0,
        "max_age_years": None,
        "sex": TrialSex.FEMALE,
        "status": "RECRUITING",
        "last_updated": datetime.date(2026, 1, 15),
    }
    return Trial.model_validate(fields | overrides)


def test_body_lists_conditions_then_interventions_then_summary() -> None:
    text = TrialText.from_trial(make_trial())

    assert text.title == "Metformin in early breast cancer"
    assert text.body == (
        "Conditions: Breast Cancer; Carcinoma, Ductal\n"
        "Interventions: Metformin; Placebo\n"
        "A randomised trial of metformin after surgery."
    )


def test_eligibility_text_is_left_out() -> None:
    text = TrialText.from_trial(make_trial())

    assert "ECOG" not in text.as_text()


def test_empty_fields_add_no_lines_or_labels() -> None:
    text = TrialText.from_trial(make_trial(conditions=[], interventions=[]))
    assert text.body == "A randomised trial of metformin after surgery."

    bare = TrialText.from_trial(make_trial(conditions=[], interventions=[], summary=""))
    assert bare.body == ""
    assert bare.as_text() == "Metformin in early breast cancer"


def test_as_text_puts_the_title_before_the_body() -> None:
    text = TrialText(title="A title", body="Conditions: Asthma")

    assert text.as_text() == "A title\nConditions: Asthma"
