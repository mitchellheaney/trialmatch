"""Domain models shared by ingestion, retrieval, the checker and the API."""

import datetime
import hashlib
import json
import uuid
from enum import StrEnum
from functools import cached_property
from typing import Annotated, Self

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


class TrialSex(StrEnum):
    """The sex a trial accepts, as ClinicalTrials.gov reports it."""

    ALL = "ALL"
    FEMALE = "FEMALE"
    MALE = "MALE"


class PatientSex(StrEnum):
    """A patient's sex; unknown is None, never ALL."""

    FEMALE = "FEMALE"
    MALE = "MALE"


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
        hashed = type(self).model_fields.keys() - _UNHASHED_FIELDS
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

    age_years: AgeYears | None
    sex: PatientSex | None
    conditions: list[str]
    key_findings: list[str]
    search_queries: list[str] = Field(min_length=3, max_length=5)


class CriterionVerdict(BaseModel):
    """The checker's verdict on one criterion, with evidence from the note.

    MET and NOT_MET must cite evidence; without it the verdict is UNKNOWN. The
    checker parses LLM output into its own wire model and downgrades to UNKNOWN
    rather than relying on this validator to reject.
    """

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


class TrialMatch(BaseModel):
    """One ranked trial with its criteria and the checker's verdicts."""

    model_config = ConfigDict(frozen=True)

    trial: Trial
    score: float
    criteria: list[Criterion]
    verdicts: list[CriterionVerdict]


class MatchResponse(BaseModel):
    """The result of one match run, returned by POST /match."""

    model_config = ConfigDict(frozen=True)

    run_id: uuid.UUID
    trials: list[TrialMatch]
    timings_ms: dict[str, float]
    usage: Usage
