"""Convert CT.gov studies into Trials, skipping and counting any that can't be."""

import datetime
import logging
import re
from collections.abc import Iterable, Mapping

from pydantic import BaseModel, ConfigDict, ValidationError

from trialmatch_agent.ctgov.api_schema import Study
from trialmatch_agent.models import Trial, TrialSex

logger = logging.getLogger(__name__)


class TrialPage(BaseModel):
    """One page of converted trials and how many studies on it were skipped."""

    model_config = ConfigDict(frozen=True)

    trials: list[Trial]
    skipped: int


class InvalidStudyError(ValueError):
    """A raw study that cannot become a Trial; studies_to_trials skips it."""

    def __init__(self, nct_id: str | None, reason: str) -> None:
        super().__init__(f"{nct_id or 'study without nctId'}: {reason}")
        self.nct_id = nct_id
        self.reason = reason


_AGE = re.compile(r"(\d+(?:\.\d+)?) (Year|Month|Week|Day|Hour|Minute)s?")
_UNITS_PER_YEAR = {
    "Year": 1.0,
    "Month": 12.0,
    "Week": 365.25 / 7,
    "Day": 365.25,
    "Hour": 365.25 * 24,
    "Minute": 365.25 * 24 * 60,
}


def parse_age_years(raw: str | None) -> float | None:
    """Parse a CT.gov age like "18 Years" or "6 Months" into years; N/A is None."""
    if raw is None or raw in ("", "N/A"):
        return None
    match = _AGE.fullmatch(raw.strip())
    if match is None:
        raise ValueError(f"unparseable age {raw!r}")
    value, unit = match.groups()
    return float(value) / _UNITS_PER_YEAR[unit]


def study_to_trial(raw_study: Mapping[str, object]) -> Trial:
    """Parse one raw CT.gov study into a Trial, or raise InvalidStudyError."""
    try:
        protocol = Study.model_validate(raw_study).protocol_section
    except ValidationError as error:
        raise InvalidStudyError(None, f"unexpected shape: {error}") from error

    ids = protocol.identification_module
    if not ids.nct_id:
        raise InvalidStudyError(None, "missing nctId")
    title = ids.brief_title or ids.official_title
    if not title:
        raise InvalidStudyError(ids.nct_id, "missing title")
    status = protocol.status_module
    if not status.overall_status:
        raise InvalidStudyError(ids.nct_id, "missing overallStatus")
    updated = status.last_update_post_date_struct
    if updated is None or updated.date is None:
        raise InvalidStudyError(ids.nct_id, "missing lastUpdatePostDate")

    eligibility = protocol.eligibility_module
    interventions = (i.name for i in protocol.arms_interventions_module.interventions)
    try:
        return Trial(
            nct_id=ids.nct_id,
            title=title,
            conditions=protocol.conditions_module.conditions,
            interventions=list(dict.fromkeys(n for n in interventions if n)),
            summary=protocol.description_module.brief_summary or "",
            eligibility_text=eligibility.eligibility_criteria or "",
            min_age_years=parse_age_years(eligibility.minimum_age),
            max_age_years=parse_age_years(eligibility.maximum_age),
            # No sex stated means no restriction, not a reason to skip the trial.
            sex=TrialSex(eligibility.sex) if eligibility.sex else TrialSex.ALL,
            status=status.overall_status,
            last_updated=datetime.date.fromisoformat(updated.date),
        )
    except ValueError as error:
        raise InvalidStudyError(ids.nct_id, str(error)) from error


def studies_to_trials(raw_studies: Iterable[Mapping[str, object]]) -> TrialPage:
    """Convert a page of raw studies, logging and counting the ones skipped."""
    trials: list[Trial] = []
    skipped = 0
    for raw_study in raw_studies:
        try:
            trials.append(study_to_trial(raw_study))
        except InvalidStudyError as error:
            skipped += 1
            logger.warning(
                "skipped invalid study",
                extra={"nct_id": error.nct_id, "reason": error.reason},
            )
    return TrialPage(trials=trials, skipped=skipped)
