"""TREC topics (patient notes) and qrels (the graded answer key), parsed."""

import xml.etree.ElementTree as ET
from collections.abc import Iterable
from enum import IntEnum
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field

from trialmatch_agent.evals.trec.files import TRACKS, fetch
from trialmatch_agent.models import NctId


class Grade(IntEnum):
    """How a TREC assessor judged one trial for one patient."""

    NOT_RELEVANT = 0
    # On topic, but the patient meets an exclusion criterion.
    EXCLUDED = 1
    ELIGIBLE = 2


class Topic(BaseModel):
    """One TREC patient note."""

    model_config = ConfigDict(frozen=True)

    year: int
    number: int = Field(ge=1)
    note: str = Field(min_length=1)


class Judgment(BaseModel):
    """One qrels line: the grade a trial got for one topic."""

    model_config = ConfigDict(frozen=True)

    topic: int = Field(ge=1)
    nct_id: NctId
    grade: Grade


class Track(BaseModel):
    """One TREC year: its patient notes and the answer key for them."""

    model_config = ConfigDict(frozen=True)

    year: int
    topics: list[Topic]
    judgments: list[Judgment]


class MalformedQrelsError(ValueError):
    """A qrels line is not `topic 0 NCT-ID grade`."""


def parse_topics(xml: bytes, year: int) -> list[Topic]:
    """Every topic in a TREC topics file, in file order.

    The year is an argument because the 2022 file still says "2021" in its
    task attribute.
    """
    root = ET.fromstring(xml)
    return [
        Topic(
            year=year,
            number=int(topic.attrib["number"]),
            note=(topic.text or "").strip(),
        )
        for topic in root.iter("topic")
    ]


def parse_qrels(text: str) -> list[Judgment]:
    """Every judgment in a TREC qrels file; raise on any malformed line."""
    judgments = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 4 or fields[1] != "0":
            raise MalformedQrelsError(f"line {line_number}: {line!r}")
        topic, _, nct_id, grade = fields
        try:
            judgments.append(
                Judgment(topic=int(topic), nct_id=nct_id, grade=Grade(int(grade)))
            )
        except ValueError as error:
            raise MalformedQrelsError(f"line {line_number}: {line!r}") from error
    return judgments


def judged_nct_ids(judgments: Iterable[Judgment]) -> frozenset[str]:
    """Every trial that some topic judged, whatever its grade."""
    return frozenset(judgment.nct_id for judgment in judgments)


def load_track(year: int, directory: Path, client: httpx.Client) -> Track:
    """One year's topics and qrels, downloaded into directory if not there yet."""
    files = TRACKS[year]
    topics = fetch(files.topics, directory, client).read_bytes()
    qrels = fetch(files.qrels, directory, client).read_text()
    return Track(
        year=year,
        topics=parse_topics(topics, year),
        judgments=parse_qrels(qrels),
    )
