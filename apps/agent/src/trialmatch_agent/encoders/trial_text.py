"""The text of a trial that every encoder reads, so dense, sparse and rerank agree."""

from typing import Self

from pydantic import BaseModel, ConfigDict

from trialmatch_agent.models import Trial

# Bump whenever from_trial's output changes, so the sync builds a new collection
# instead of mixing vectors of old and new text in one.
TEXT_RECIPE_VERSION = 1


class TrialText(BaseModel):
    """A trial's title and the body text encoded with it."""

    model_config = ConfigDict(frozen=True)

    title: str
    body: str

    @classmethod
    def from_trial(cls, trial: Trial) -> Self:
        """Title, with conditions, interventions and summary as the body.

        Eligibility text is left out: it is long, MedCPT reads only 512 tokens,
        and the criterion checker reads it later. Conditions and interventions
        come before the summary so truncation cuts the summary, not them.
        """
        lines = []
        # "; " because condition names can contain commas ("Carcinoma, Ductal").
        if trial.conditions:
            lines.append("Conditions: " + "; ".join(trial.conditions))
        if trial.interventions:
            lines.append("Interventions: " + "; ".join(trial.interventions))
        if trial.summary:
            lines.append(trial.summary)
        return cls(title=trial.title, body="\n".join(lines))

    def as_text(self) -> str:
        """Title and body as one string, for models that read a single text."""
        return f"{self.title}\n{self.body}" if self.body else self.title
