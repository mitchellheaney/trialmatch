"""ClinicalTrials.gov v2 client: page through recruiting studies as Trials."""

import datetime
import logging
import re
import time
from collections.abc import Callable, Iterator, Mapping

import httpx
from pydantic import BaseModel, ConfigDict, ValidationError
from pydantic.alias_generators import to_camel
from tenacity import (
    RetryCallState,
    Retrying,
    before_sleep_log,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from trialmatch_agent import __version__
from trialmatch_agent.models import Trial, TrialSex

logger = logging.getLogger(__name__)

BASE_URL = "https://clinicaltrials.gov/api/v2"
MAX_PAGE_SIZE = 1000
_MAX_ATTEMPTS = 5
_MAX_WAIT_SECONDS = 60.0

_FIELDS = ",".join(
    [
        "protocolSection.identificationModule.nctId",
        "protocolSection.identificationModule.briefTitle",
        "protocolSection.identificationModule.officialTitle",
        "protocolSection.statusModule.overallStatus",
        "protocolSection.statusModule.lastUpdatePostDateStruct",
        "protocolSection.conditionsModule.conditions",
        "protocolSection.armsInterventionsModule.interventions.name",
        "protocolSection.descriptionModule.briefSummary",
        "protocolSection.eligibilityModule",
    ]
)


class _CtGovModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, extra="ignore", frozen=True)


class _Identification(_CtGovModel):
    nct_id: str | None = None
    brief_title: str | None = None
    official_title: str | None = None


class _DateStruct(_CtGovModel):
    date: str | None = None


class _Status(_CtGovModel):
    overall_status: str | None = None
    last_update_post_date_struct: _DateStruct | None = None


class _Conditions(_CtGovModel):
    conditions: list[str] = []


class _Intervention(_CtGovModel):
    name: str | None = None


class _ArmsInterventions(_CtGovModel):
    interventions: list[_Intervention] = []


class _Description(_CtGovModel):
    brief_summary: str | None = None


class _Eligibility(_CtGovModel):
    eligibility_criteria: str | None = None
    sex: str | None = None
    minimum_age: str | None = None
    maximum_age: str | None = None


class _ProtocolSection(_CtGovModel):
    identification_module: _Identification = _Identification()
    status_module: _Status = _Status()
    conditions_module: _Conditions = _Conditions()
    arms_interventions_module: _ArmsInterventions = _ArmsInterventions()
    description_module: _Description = _Description()
    eligibility_module: _Eligibility = _Eligibility()


class _Study(_CtGovModel):
    protocol_section: _ProtocolSection = _ProtocolSection()


class _StudiesResponse(_CtGovModel):
    total_count: int | None = None
    # Kept raw so one malformed study is skipped instead of failing the page.
    studies: list[dict[str, object]] = []
    next_page_token: str | None = None


class TrialPage(BaseModel):
    """One page of converted trials and how many studies on it were skipped."""

    model_config = ConfigDict(frozen=True)

    trials: list[Trial]
    skipped: int


class InvalidStudyError(ValueError):
    """A raw study that cannot become a Trial; fetch_recruiting_trials skips it."""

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
        protocol = _Study.model_validate(raw_study).protocol_section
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


def make_ctgov_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """An httpx client for the CT.gov API with a timeout and a generic User-Agent."""
    return httpx.Client(
        base_url=BASE_URL,
        timeout=30.0,
        headers={"User-Agent": f"trialmatch-agent/{__version__}"},
        transport=transport,
    )


def fetch_recruiting_trials(
    client: httpx.Client,
    *,
    page_size: int = MAX_PAGE_SIZE,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[int, Iterator[TrialPage]]:
    """Fetch page one now and return CT.gov's totalCount with every page lazily."""
    params: dict[str, str | int] = {
        "filter.overallStatus": "RECRUITING",
        "pageSize": page_size,
        "countTotal": "true",
        "fields": _FIELDS,
    }
    first = _fetch_page_with_retries(client, params, sleep)
    # CT.gov only reports totalCount on the first page.
    if first.total_count is None:
        raise ValueError("CT.gov omitted totalCount despite countTotal=true")

    def all_pages() -> Iterator[TrialPage]:
        page = first
        while True:
            yield _page_to_trials(page)
            if page.next_page_token is None:
                return
            page = _fetch_page_with_retries(
                client, params | {"pageToken": page.next_page_token}, sleep
            )

    return first.total_count, all_pages()


def _page_to_trials(page: _StudiesResponse) -> TrialPage:
    trials: list[Trial] = []
    skipped = 0
    for raw_study in page.studies:
        try:
            trials.append(study_to_trial(raw_study))
        except InvalidStudyError as error:
            skipped += 1
            logger.warning(
                "skipped invalid study",
                extra={"nct_id": error.nct_id, "reason": error.reason},
            )
    return TrialPage(trials=trials, skipped=skipped)


def _fetch_page_with_retries(
    client: httpx.Client,
    params: Mapping[str, str | int],
    sleep: Callable[[float], None],
) -> _StudiesResponse:
    retrying = Retrying(
        retry=retry_if_exception(_is_retryable_error),
        wait=_retry_delay_seconds,
        stop=stop_after_attempt(_MAX_ATTEMPTS),
        sleep=sleep,
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    return retrying(_fetch_page_once, client, params)


def _fetch_page_once(
    client: httpx.Client, params: Mapping[str, str | int]
) -> _StudiesResponse:
    response = client.get("/studies", params=params)
    response.raise_for_status()
    return _StudiesResponse.model_validate_json(response.content)


def _is_retryable_error(error: BaseException) -> bool:
    if isinstance(error, httpx.HTTPStatusError):
        code = error.response.status_code
        return code == 429 or code >= 500
    return isinstance(error, httpx.TransportError)


_exponential_backoff = wait_exponential_jitter(initial=1, max=30)


def _retry_delay_seconds(state: RetryCallState) -> float:
    error = state.outcome.exception() if state.outcome else None
    if isinstance(error, httpx.HTTPStatusError):
        retry_after = error.response.headers.get("Retry-After", "")
        if retry_after.isdigit():
            return min(float(retry_after), _MAX_WAIT_SECONDS)
    return _exponential_backoff(state)
