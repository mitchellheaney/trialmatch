import datetime
import zipfile
from pathlib import Path

import pytest

from trialmatch_agent.ctgov import InvalidStudyError
from trialmatch_agent.evals.trec.snapshot import clinical_study_to_trial, snapshot_pages
from trialmatch_agent.models import Trial, TrialSex

FIXTURES = Path(__file__).parent / "fixtures" / "trec"


def xml(nct_id: str) -> bytes:
    return (FIXTURES / f"{nct_id}.xml").read_bytes()


def test_open_maximum_age_and_crlf_textblocks() -> None:
    trial = clinical_study_to_trial(xml("NCT00002814"))

    assert trial.nct_id == "NCT00002814"
    assert trial.title == "Combination Chemotherapy for Patients With Brain Cancer"
    assert trial.conditions == ["Brain and Central Nervous System Tumors"]
    assert trial.interventions == [
        "filgrastim",
        "paclitaxel",
        "topotecan hydrochloride",
    ]
    assert (trial.min_age_years, trial.max_age_years) == (18.0, None)
    assert trial.sex is TrialSex.ALL
    assert trial.status == "COMPLETED"
    assert trial.last_updated == datetime.date(2011, 10, 27)
    assert trial.summary.startswith(
        "RATIONALE: Drugs used in chemotherapy use different ways to stop tumor "
        "cells from dividing so\nthey stop growing or die."
    )
    assert trial.summary.endswith("that is refractory or recurrent.")
    assert "\r" not in trial.eligibility_text
    assert trial.eligibility_text.startswith(
        "DISEASE CHARACTERISTICS: Biopsy proven glioblastoma multiforme"
    )
    assert "within 2 weeks of entry\n\nPATIENT CHARACTERISTICS:" in (
        trial.eligibility_text
    )


def test_ages_in_months_and_unknown_status() -> None:
    trial = clinical_study_to_trial(xml("NCT00004364"))

    assert (trial.min_age_years, trial.max_age_years) == (0.5, 70.0)
    assert trial.status == "UNKNOWN"
    assert trial.summary == (
        "OBJECTIVES:\n\nI. Define the phenotype and genotype of previously "
        "unrecognized types of familial diabetes\ninsipidus (FDI) in kindreds "
        "with atypical or novel forms of FDI."
    )


def test_missing_eligibility_means_no_limits_and_no_criteria() -> None:
    trial = clinical_study_to_trial(xml("NCT00156780"))

    assert trial.sex is TrialSex.ALL
    assert (trial.min_age_years, trial.max_age_years) == (None, None)
    assert trial.eligibility_text == ""
    assert trial.conditions == [
        "Congestive Heart Failure",
        "Chronic Obstructive Pulmonary Disease",
    ]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (b"<overall_status>Completed", b"<overall_status>Paused"),
        (b"<minimum_age>18 Years", b"<minimum_age>eighteen"),
        (b"October 27, 2011</last_update_posted>", b"Soon</last_update_posted>"),
    ],
)
def test_unparseable_study_raises_invalid_study_error(old: bytes, new: bytes) -> None:
    raw = xml("NCT00002814")
    assert old in raw

    with pytest.raises(InvalidStudyError) as error:
        clinical_study_to_trial(raw.replace(old, new))

    assert error.value.nct_id == "NCT00002814"


def zip_of(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("ClinicalTrials.2021-04-27.part1/NCT0000xxxx/", b"")
        for name, content in members.items():
            archive.writestr(f"ClinicalTrials.2021-04-27.part1/{name}", content)
    return path


def nct_ids(trials: list[Trial]) -> list[str]:
    return [trial.nct_id for trial in trials]


def test_only_wanted_trials_are_read_and_invalid_ones_counted(
    tmp_path: Path,
) -> None:
    broken = xml("NCT00004364").replace(b"Unknown status", b"Paused")
    first = zip_of(
        tmp_path / "part1.zip",
        {
            "NCT0000xxxx/NCT00002814.xml": xml("NCT00002814"),
            # Not wanted, and not XML: reading it would raise.
            "NCT0000xxxx/NCT00000001.xml": b"not xml",
        },
    )
    second = zip_of(
        tmp_path / "part2.zip",
        {
            "NCT0000xxxx/NCT00004364.xml": broken,
            "NCT0015xxxx/NCT00156780.xml": xml("NCT00156780"),
        },
    )
    wanted = {"NCT00002814", "NCT00004364", "NCT00156780", "NCT09999999"}

    pages = list(snapshot_pages([first, second], wanted, page_size=2))

    assert [nct_ids(page.trials) for page in pages] == [
        ["NCT00002814"],
        ["NCT00156780"],
    ]
    assert [page.skipped for page in pages] == [1, 0]
