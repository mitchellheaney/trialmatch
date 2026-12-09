"""What decides a trial's vectors: the index model revisions and the text recipe."""

import hashlib
import json

from pydantic import BaseModel, ConfigDict, Field

from trialmatch_agent.encoders.pinned_models import INDEX_MODELS, CommitSha
from trialmatch_agent.encoders.trial_text import TEXT_RECIPE_VERSION


class EmbeddingSpec(BaseModel):
    """Everything that, if changed, makes stored vectors incomparable with new ones."""

    model_config = ConfigDict(frozen=True)

    model_revisions: dict[str, CommitSha]
    text_recipe_version: int = Field(ge=1)

    @property
    def short_hash(self) -> str:
        """The first 8 hex digits of sha256 over the spec's canonical JSON."""
        canonical = json.dumps(
            self.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
        )
        return hashlib.sha256(canonical.encode()).hexdigest()[:8]


CURRENT_SPEC = EmbeddingSpec(
    model_revisions={model.repo_id: model.revision for model in INDEX_MODELS},
    text_recipe_version=TEXT_RECIPE_VERSION,
)
