"""Read judged trials out of the 2021 ClinicalTrials.gov snapshot zips.

The snapshot holds one legacy `<clinical_study>` XML file per trial. The
zips are checksum-pinned, so the stdlib parser reads them as trusted input.
"""

import datetime
import itertools
import logging
import re
import textwrap
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Collection, Iterable, Iterator, Mapping
from pathlib import Path
from types import MappingProxyType

from trialmatch_agent.ctgov import InvalidStudyError, TrialPage, parse_age_years
from trialmatch_agent.models import Trial, TrialSex

logger = logging.getLogger(__name__)

PAGE_SIZE = 1000

# The legacy XML spells statuses as prose; the index stores API v2's enum.
_STATUS: Mapping[str, str] = MappingProxyType(
    {
        "Active, not recruiting": "ACTIVE_NOT_RECRUITING",
        "Approved for marketing": "APPROVED_FOR_MARKETING",
        "Available": "AVAILABLE",
        "Completed": "COMPLETED",
        "Enrolling by invitation": "ENROLLING_BY_INVITATION",
        "No longer available": "NO_LONGER_AVAILABLE",
        "Not yet recruiting": "NOT_YET_RECRUITING",
        "Recruiting": "RECRUITING",
        "Suspended": "SUSPENDED",
        "Temporarily not available": "TEMPORARILY_NOT_AVAILABLE",
        "Terminated": "TERMINATED",
        "Unknown status": "UNKNOWN",
        "Withdrawn": "WITHDRAWN",
        "Withheld": "WITHHELD",
    }
)

_MEMBER = re.compile(r"(NCT\d{8})\.xml$")


def clinical_study_to_trial(xml: bytes) -> Trial:
    """Parse one snapshot XML file into a Trial, or raise InvalidStudyError."""
    study = ET.fromstring(xml)
    nct_id = study.findtext("id_info/nct_id")
    if not nct_id:
        raise InvalidStudyError(None, "missing nct_id")
    title = study.findtext("brief_title") or study.findtext("official_title")
    if not title:
        raise InvalidStudyError(nct_id, "missing title")
    raw_status = study.findtext("overall_status")
    status = _STATUS.get(raw_status or "")
    if status is None:
        raise InvalidStudyError(nct_id, f"unknown overall_status {raw_status!r}")
    updated = study.findtext("last_update_posted")
    if not updated:
        raise InvalidStudyError(nct_id, "missing last_update_posted")

    gender = study.findtext("eligibility/gender")
    try:
        return Trial(
            nct_id=nct_id,
            title=title,
            conditions=[c.text for c in study.iterfind("condition") if c.text],
            interventions=list(
                dict.fromkeys(
                    i.text
                    for i in study.iterfind("intervention/intervention_name")
                    if i.text
                )
            ),
            summary=_textblock(study, "brief_summary"),
            eligibility_text=_textblock(study, "eligibility/criteria"),
            min_age_years=parse_age_years(study.findtext("eligibility/minimum_age")),
            max_age_years=parse_age_years(study.findtext("eligibility/maximum_age")),
            # No gender stated means no restriction, as in ctgov.study_to_trial.
            sex=TrialSex(gender.upper()) if gender else TrialSex.ALL,
            status=status,
            last_updated=datetime.datetime.strptime(updated, "%B %d, %Y").date(),
        )
    except ValueError as error:
        raise InvalidStudyError(nct_id, str(error)) from error


def snapshot_pages(
    zip_paths: Iterable[Path], wanted: Collection[str], page_size: int = PAGE_SIZE
) -> Iterator[TrialPage]:
    """The wanted trials in the zips, page by page; other members are never read."""
    studies = (
        archive.read(member)
        for archive in _open_each(zip_paths)
        for member in archive.infolist()
        if (match := _MEMBER.search(member.filename)) and match[1] in wanted
    )
    for page in itertools.batched(studies, page_size, strict=False):
        trials: list[Trial] = []
        skipped = 0
        for xml in page:
            try:
                trials.append(clinical_study_to_trial(xml))
            except InvalidStudyError as error:
                skipped += 1
                logger.warning(
                    "skipped invalid study",
                    extra={"nct_id": error.nct_id, "reason": error.reason},
                )
        yield TrialPage(trials=trials, skipped=skipped)


def _open_each(zip_paths: Iterable[Path]) -> Iterator[zipfile.ZipFile]:
    for path in zip_paths:
        with zipfile.ZipFile(path) as archive:
            yield archive


def _textblock(study: ET.Element, path: str) -> str:
    # Blocks are indented to the XML nesting and end lines with &#xD;.
    text = study.findtext(f"{path}/textblock") or ""
    return textwrap.dedent(text.replace("\r", "")).strip()
