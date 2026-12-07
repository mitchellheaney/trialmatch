import datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from trialmatch_agent.ctgov import study_to_trial
from trialmatch_agent.encoders.trial_text import TEXT_RECIPE_VERSION, TrialText
from trialmatch_agent.models import Trial, TrialSex

CTGOV_FIXTURES = Path(__file__).parent / "fixtures" / "ctgov"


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


# sha256 of TrialText.from_trial(...).model_dump_json() for the recorded study,
# one entry per TEXT_RECIPE_VERSION. Add a new entry; never edit an old one.
RECIPE_GOLDENS = {
    1: "f9b897cba80fd2012677db6aa9c02c5624fbe9b0fbdf0bc55ad491fd21ffa4fa",
}


def test_from_trial_output_is_pinned_to_the_text_recipe_version() -> None:
    raw = json.loads((CTGOV_FIXTURES / "recruiting_page1.json").read_text())
    text = TrialText.from_trial(study_to_trial(raw["studies"][0]))
    digest = hashlib.sha256(text.model_dump_json().encode()).hexdigest()

    assert RECIPE_GOLDENS.get(TEXT_RECIPE_VERSION) == digest, (
        "TrialText.from_trial output changed, and stored vectors were embedded "
        "from the old text. Bump TEXT_RECIPE_VERSION in trial_text.py and record "
        f"this digest under the new version in RECIPE_GOLDENS: {digest}"
    )
