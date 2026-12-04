"""How a trial is stored as a Qdrant point: its ID and its payload."""

import datetime
import uuid
from typing import Annotated, Self

from pydantic import AfterValidator, AwareDatetime

from trialmatch_agent.models import Trial

UtcDatetime = Annotated[
    AwareDatetime, AfterValidator(lambda moment: moment.astimezone(datetime.UTC))
]


def point_id(nct_id: str) -> uuid.UUID:
    """The stable Qdrant point ID for a trial, since Qdrant rejects string IDs."""
    return uuid.uuid5(uuid.NAMESPACE_URL, nct_id)


class TrialPoint(Trial):
    """A trial's Qdrant payload: its fields plus when the sync last saw it."""

    last_seen_at: UtcDatetime

    @classmethod
    def from_trial(cls, trial: Trial, last_seen_at: datetime.datetime) -> Self:
        """The payload for a trial the sync saw at last_seen_at."""
        return cls(**dict(trial), last_seen_at=last_seen_at)
