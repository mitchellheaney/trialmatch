"""CT.gov's study JSON as the API sends it, and the fields we request.

Only this package reads these models; the rest of the app sees Trial.
"""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

FIELDS = ",".join(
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


class CtGovModel(BaseModel):
    """Base for CT.gov models: camelCase aliases, unknown fields ignored."""

    model_config = ConfigDict(alias_generator=to_camel, extra="ignore", frozen=True)


class Identification(CtGovModel):
    """protocolSection.identificationModule."""

    nct_id: str | None = None
    brief_title: str | None = None
    official_title: str | None = None


class DateStruct(CtGovModel):
    """A CT.gov date struct such as lastUpdatePostDateStruct."""

    date: str | None = None


class Status(CtGovModel):
    """protocolSection.statusModule."""

    overall_status: str | None = None
    last_update_post_date_struct: DateStruct | None = None


class Conditions(CtGovModel):
    """protocolSection.conditionsModule."""

    conditions: list[str] = []


class Intervention(CtGovModel):
    """One entry of armsInterventionsModule.interventions."""

    name: str | None = None


class ArmsInterventions(CtGovModel):
    """protocolSection.armsInterventionsModule."""

    interventions: list[Intervention] = []


class Description(CtGovModel):
    """protocolSection.descriptionModule."""

    brief_summary: str | None = None


class Eligibility(CtGovModel):
    """protocolSection.eligibilityModule."""

    eligibility_criteria: str | None = None
    sex: str | None = None
    minimum_age: str | None = None
    maximum_age: str | None = None


class ProtocolSection(CtGovModel):
    """A study's protocolSection, the only section we request."""

    identification_module: Identification = Identification()
    status_module: Status = Status()
    conditions_module: Conditions = Conditions()
    arms_interventions_module: ArmsInterventions = ArmsInterventions()
    description_module: Description = Description()
    eligibility_module: Eligibility = Eligibility()


class Study(CtGovModel):
    """One study from the /studies response."""

    protocol_section: ProtocolSection = ProtocolSection()


class StudiesResponse(CtGovModel):
    """One page of the /studies response."""

    total_count: int | None = None
    # Kept raw so one malformed study is skipped instead of failing the page.
    studies: list[dict[str, object]] = []
    next_page_token: str | None = None
