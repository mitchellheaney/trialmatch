"""Domain models shared by ingestion, retrieval, the checker and the API."""

import datetime
import hashlib
import json
import uuid
from enum import StrEnum
from functools import cached_property
from typing import Annotated, NamedTuple, Self

from anthropic.types import Usage as MessageUsage
from anthropic.types.beta import BetaUsage
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
    model_validator,
)

NctId = Annotated[str, StringConstraints(pattern=r"^NCT\d{8}$")]
AgeYears = Annotated[float, Field(ge=0)]

# Same year length as ctgov.parse_age_years, so patient and trial ages agree.
_DAYS_PER_MONTH = 365.25 / 12
# Anything older is a misread, not a patient.
_MAX_AGE_MONTHS = 150 * 12


class TrialSex(StrEnum):
    """The sex a trial accepts, as ClinicalTrials.gov reports it."""

    ALL = "ALL"
    FEMALE = "FEMALE"
    MALE = "MALE"


class PatientSex(StrEnum):
    """A patient's sex; unknown is None, never ALL."""

    FEMALE = "FEMALE"
    MALE = "MALE"
    # Stated in the note but neither FEMALE nor MALE (for example intersex).
    # Retrieval treats it like unknown and leaves sex to the criterion checker.
    OTHER = "OTHER"


class Age(NamedTuple):
    """An age as whole years plus the months left over."""

    years: int
    months: int


class StatedAge(BaseModel):
    """An age copied from a note in the units it was written in, unconverted."""

    model_config = ConfigDict(frozen=True)

    years: int = Field(ge=0)
    months: int = Field(ge=0)
    weeks: int = Field(ge=0)
    days: int = Field(ge=0)

    @property
    def total_months(self) -> int:
        """The age in whole completed months."""
        days = self.weeks * 7 + self.days
        return self.years * 12 + self.months + int(days / _DAYS_PER_MONTH)

    @model_validator(mode="after")
    def _plausible(self) -> Self:
        if self.total_months > _MAX_AGE_MONTHS:
            raise ValueError(f"an age of {self.total_months} months is implausible")
        return self


class CriterionType(StrEnum):
    """Which section of the eligibility text a criterion came from."""

    INCLUSION = "inclusion"
    EXCLUSION = "exclusion"
    UNKNOWN = "unknown"


class Verdict(StrEnum):
    """Whether the patient note shows a criterion is met."""

    MET = "met"
    NOT_MET = "not_met"
    UNKNOWN = "unknown"


# Neither field changes what we embed. last_updated moves on edits to fields
# we don't index, so hashing it would force needless re-embeds.
_UNHASHED_FIELDS = frozenset({"status", "last_updated"})


class Trial(BaseModel):
    """A recruiting trial, normalised from ClinicalTrials.gov."""

    model_config = ConfigDict(frozen=True)

    nct_id: NctId
    title: str
    conditions: list[str]
    interventions: list[str]
    summary: str
    eligibility_text: str
    min_age_years: AgeYears | None
    max_age_years: AgeYears | None
    sex: TrialSex
    status: str
    last_updated: datetime.date

    @computed_field  # type: ignore[prop-decorator]
    @cached_property
    def content_hash(self) -> str:
        """sha256 of the indexed and filter fields; changes mean re-embed."""
        hashed = Trial.model_fields.keys() - _UNHASHED_FIELDS
        content = self.model_dump(mode="json", include=set(hashed))
        canonical = json.dumps(
            content, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(canonical.encode()).hexdigest()


class Criterion(BaseModel):
    """One eligibility criterion split out of a trial's eligibility text."""

    model_config = ConfigDict(frozen=True)

    type: CriterionType
    index: int = Field(ge=0)
    text: str


class PatientProfile(BaseModel):
    """What the agent extracts from a patient note to drive retrieval."""

    model_config = ConfigDict(frozen=True)

    # Claude copies the age as written and code converts it, so a slip in
    # model arithmetic cannot drop the right trials from the age filter.
    stated_age: StatedAge | None
    sex: PatientSex | None
    conditions: list[str]
    key_findings: list[str]
    search_queries: list[str] = Field(min_length=3, max_length=5)

    @property
    def age_months(self) -> int | None:
        """The age in whole completed months."""
        return None if self.stated_age is None else self.stated_age.total_months

    @property
    def age(self) -> Age | None:
        """The age as years plus months, for display."""
        if self.age_months is None:
            return None
        return Age(*divmod(self.age_months, 12))

    @property
    def age_years(self) -> float | None:
        """The age in fractional years, comparable with Trial.min_age_years."""
        if self.age_months is None:
            return None
        return self.age_months / 12


class CriterionVerdict(BaseModel):
    """The checker's verdict on one criterion, with evidence from the note."""

    model_config = ConfigDict(frozen=True)

    criterion_index: int = Field(ge=0)
    verdict: Verdict
    evidence_sentence_ids: list[int] = Field(default_factory=list)
    evidence_quote: str | None = None
    rationale: str

    @model_validator(mode="after")
    def _decisive_verdict_needs_evidence(self) -> Self:
        if self.verdict is Verdict.UNKNOWN:
            return self
        if not self.evidence_quote or not self.evidence_quote.strip():
            raise ValueError(f"{self.verdict} verdict needs an evidence_quote")
        if not self.evidence_sentence_ids:
            raise ValueError(f"{self.verdict} verdict needs evidence_sentence_ids")
        return self


class Usage(BaseModel):
    """Token usage summed over the LLM calls in one match run."""

    model_config = ConfigDict(frozen=True)

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cache_read_input_tokens: int = Field(default=0, ge=0)
    cache_creation_input_tokens: int = Field(default=0, ge=0)

    @classmethod
    def from_api(cls, usage: MessageUsage | BetaUsage) -> Self:
        """The usage the Messages API reported for one response."""
        return cls(
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_read_input_tokens=usage.cache_read_input_tokens or 0,
            cache_creation_input_tokens=usage.cache_creation_input_tokens or 0,
        )

    def __add__(self, other: "Usage") -> "Usage":
        """Both usages summed field by field."""
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_read_input_tokens=(
                self.cache_read_input_tokens + other.cache_read_input_tokens
            ),
            cache_creation_input_tokens=(
                self.cache_creation_input_tokens + other.cache_creation_input_tokens
            ),
        )


class TrialMatch(BaseModel):
    """One ranked trial with its criteria and the checker's verdicts."""

    model_config = ConfigDict(frozen=True)

    trial: Trial
    score: float
    criteria: list[Criterion]
    verdicts: list[CriterionVerdict]


class PatientSummary(BaseModel):
    """Who the note describes, so the web app can title a saved run."""

    model_config = ConfigDict(frozen=True)

    age_months: int | None
    sex: PatientSex | None
    conditions: list[str]


class MatchResponse(BaseModel):
    """The result of one match run, returned by POST /match."""

    model_config = ConfigDict(frozen=True)

    run_id: uuid.UUID
    patient: PatientSummary
    trials: list[TrialMatch]
    timings_ms: dict[str, float]
    usage: Usage
