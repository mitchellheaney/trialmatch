import datetime
import json
import logging
from pathlib import Path
from typing import Any

import httpx
import pytest

from trialmatch_agent.ctgov import (
    InvalidStudyError,
    fetch_recruiting_trials,
    make_ctgov_client,
    parse_age_years,
    study_to_trial,
)
from trialmatch_agent.models import TrialSex

FIXTURES = Path(__file__).parent / "fixtures" / "ctgov"


def load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / name).read_text())
    return data


def recorded_study(nct_id: str) -> dict[str, Any]:
    pages = [load("recruiting_page1.json"), load("recruiting_page2.json")]
    studies = [study for page in pages for study in page["studies"]]
    return next(
        s
        for s in studies
        if s["protocolSection"]["identificationModule"]["nctId"] == nct_id
    )


def edited_study(index: int) -> dict[str, Any]:
    study: dict[str, Any] = load("edited_page_with_sparse_and_bad_studies.json")[
        "studies"
    ][index]
    return study


class FakeCtGov:
    def __init__(self, *replies: httpx.Response | Exception) -> None:
        self.replies = list(replies)
        self.requests: list[httpx.Request] = []
        self.sleeps: list[float] = []
        self.client = make_ctgov_client(httpx.MockTransport(self._handle))

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def fetch(self) -> tuple[int, list[Any]]:
        total, pages = fetch_recruiting_trials(self.client, sleep=self.sleeps.append)
        return total, list(pages)


def page(name: str) -> httpx.Response:
    return httpx.Response(200, json=load(name))


def both_pages() -> tuple[httpx.Response, httpx.Response]:
    return page("recruiting_page1.json"), page("recruiting_page2.json")


@pytest.mark.parametrize(
    ("raw", "years"),
    [
        ("18 Years", 18.0),
        ("1 Year", 1.0),
        ("6 Months", 0.5),
        ("1 Month", 1 / 12),
        ("3 Weeks", 21 / 365.25),
        ("29 Days", 29 / 365.25),
        ("1 Day", 1 / 365.25),
        ("12 Hours", 0.5 / 365.25),
        ("30 Minutes", 30 / (365.25 * 24 * 60)),
        ("N/A", None),
        ("", None),
        (None, None),
    ],
)
def test_parse_age_converts_ctgov_ages_to_years(
    raw: str | None, years: float | None
) -> None:
    assert parse_age_years(raw) == pytest.approx(years)


@pytest.mark.parametrize("raw", ["eighteen", "18", "18 Decades", "-1 Years"])
def test_parse_age_rejects_unparseable_strings(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_age_years(raw)


def test_study_to_trial_maps_a_recorded_study() -> None:
    trial = study_to_trial(recorded_study("NCT05370820"))

    assert trial.nct_id == "NCT05370820"
    assert trial.title == "Prevention of Postpartum Hemorrhage With Tranexamic Acid"
    assert trial.conditions == ["Post Partum Hemorrhage"]
    assert trial.interventions == ["Tranexamic acid", "No intervention"]
    assert trial.summary.startswith("In part 1 of the study, the investigators")
    assert trial.eligibility_text.startswith(
        "Inclusion Criteria:\n\n* Women who are scheduled to under"
    )
    assert trial.min_age_years == 18.0
    assert trial.max_age_years == 50.0
    assert trial.sex is TrialSex.FEMALE
    assert trial.status == "RECRUITING"
    assert trial.last_updated == datetime.date(2026, 10, 16)


def test_study_to_trial_converts_neonatal_ages_in_weeks() -> None:
    trial = study_to_trial(recorded_study("NCT07688746"))

    assert trial.min_age_years == pytest.approx(3 * 7 / 365.25)
    assert trial.max_age_years == pytest.approx(20 * 7 / 365.25)


def test_study_to_trial_leaves_absent_ages_unbounded() -> None:
    trial = study_to_trial(recorded_study("NCT03643718"))

    assert trial.min_age_years is None
    assert trial.max_age_years is None


def test_study_to_trial_defaults_fields_missing_from_edited_sparse_study() -> None:
    trial = study_to_trial(edited_study(1))

    assert trial.nct_id == "NCT07345286"
    assert trial.title == (
        "Aspects Cliniques, Prise en Charge et Surveillance Des Maladies "
        "fébriles en RDC"
    )
    assert trial.sex is TrialSex.ALL
    assert trial.summary == ""
    assert trial.eligibility_text == ""
    assert trial.conditions == []
    assert trial.interventions == []
    assert trial.min_age_years == pytest.approx(2 / 12)


@pytest.mark.parametrize(
    ("index", "nct_id"),
    [(2, None), (3, "NCT05370820"), (4, "NCT07688746")],
    ids=["edited_no_nct_id", "edited_bad_age", "edited_no_last_update"],
)
def test_study_to_trial_rejects_edited_bad_studies(
    index: int, nct_id: str | None
) -> None:
    with pytest.raises(InvalidStudyError) as caught:
        study_to_trial(edited_study(index))

    assert caught.value.nct_id == nct_id


def test_sends_recruiting_query_with_fields_to_ctgov() -> None:
    ctgov = FakeCtGov(*both_pages())
    ctgov.fetch()

    request = ctgov.requests[0]
    assert (
        request.url.copy_with(query=None) == "https://clinicaltrials.gov/api/v2/studies"
    )
    assert request.url.params["filter.overallStatus"] == "RECRUITING"
    assert request.url.params["pageSize"] == "1000"
    assert request.url.params["countTotal"] == "true"
    assert set(request.url.params["fields"].split(",")) >= {
        "protocolSection.identificationModule.nctId",
        "protocolSection.identificationModule.briefTitle",
        "protocolSection.identificationModule.officialTitle",
        "protocolSection.statusModule.overallStatus",
        "protocolSection.statusModule.lastUpdatePostDateStruct",
        "protocolSection.conditionsModule.conditions",
        "protocolSection.armsInterventionsModule.interventions.name",
        "protocolSection.descriptionModule.briefSummary",
        "protocolSection.eligibilityModule",
    }
    assert request.headers["User-Agent"].startswith("trialmatch-agent/")


def test_follows_next_page_token_until_absent() -> None:
    ctgov = FakeCtGov(*both_pages())
    total, pages = ctgov.fetch()

    assert total == 5
    first, second = ctgov.requests
    assert "pageToken" not in first.url.params
    assert (
        second.url.params["pageToken"] == load("recruiting_page1.json")["nextPageToken"]
    )
    assert [t.nct_id for p in pages for t in p.trials] == [
        "NCT03643718",
        "NCT05370820",
        "NCT07688746",
        "NCT07686770",
        "NCT07345286",
    ]
    assert sum(p.skipped for p in pages) == 0


def test_requires_total_count_on_the_first_page() -> None:
    with pytest.raises(ValueError):
        FakeCtGov(page("recruiting_page2.json")).fetch()


def test_skips_and_logs_bad_studies_but_yields_the_rest(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ctgov = FakeCtGov(page("edited_page_with_sparse_and_bad_studies.json"))
    with caplog.at_level(logging.WARNING):
        _, pages = ctgov.fetch()

    (only,) = pages
    assert [t.nct_id for t in only.trials] == ["NCT07686770", "NCT07345286"]
    assert only.skipped == 3
    assert [getattr(r, "nct_id", "absent") for r in caplog.records] == [
        None,
        "NCT05370820",
        "NCT07688746",
    ]


def test_retries_429_after_the_retry_after_delay() -> None:
    ctgov = FakeCtGov(httpx.Response(429, headers={"Retry-After": "7"}), *both_pages())
    _, pages = ctgov.fetch()

    assert len(ctgov.requests) == 3
    assert ctgov.sleeps == [7.0]
    assert sum(len(p.trials) for p in pages) == 5


def test_retries_transport_errors() -> None:
    ctgov = FakeCtGov(httpx.ConnectError("connection reset"), *both_pages())
    _, pages = ctgov.fetch()

    assert len(ctgov.requests) == 3
    assert len(ctgov.sleeps) == 1
    assert sum(len(p.trials) for p in pages) == 5


def test_gives_up_after_five_server_errors() -> None:
    ctgov = FakeCtGov(*(httpx.Response(503) for _ in range(5)))

    with pytest.raises(httpx.HTTPStatusError):
        ctgov.fetch()
    assert len(ctgov.requests) == 5
    assert len(ctgov.sleeps) == 4


def test_does_not_retry_other_client_errors() -> None:
    ctgov = FakeCtGov(httpx.Response(404))

    with pytest.raises(httpx.HTTPStatusError):
        ctgov.fetch()
    assert len(ctgov.requests) == 1
