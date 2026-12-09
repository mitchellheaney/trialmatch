import pytest

from trialmatch_agent.encoders.embedding_spec import CURRENT_SPEC, EmbeddingSpec
from trialmatch_agent.encoders.pinned_models import (
    ARTICLE_ENCODER,
    BM25,
    CROSS_ENCODER,
    QUERY_ENCODER,
)
from trialmatch_agent.encoders.trial_text import TEXT_RECIPE_VERSION

SPEC = EmbeddingSpec(
    model_revisions={"ncbi/MedCPT-Article-Encoder": "a" * 40, "Qdrant/bm25": "b" * 40},
    text_recipe_version=1,
)


def test_current_spec_holds_the_index_models_and_the_text_recipe() -> None:
    assert CURRENT_SPEC.model_revisions == {
        "ncbi/MedCPT-Article-Encoder": ARTICLE_ENCODER.revision,
        "ncbi/MedCPT-Query-Encoder": QUERY_ENCODER.revision,
        "Qdrant/bm25": BM25.revision,
    }
    assert CROSS_ENCODER.repo_id not in CURRENT_SPEC.model_revisions
    assert CURRENT_SPEC.text_recipe_version == TEXT_RECIPE_VERSION


def test_short_hash_is_8_hex_digits_and_ignores_key_order() -> None:
    reordered = EmbeddingSpec(
        model_revisions=dict(reversed(SPEC.model_revisions.items())),
        text_recipe_version=1,
    )

    assert len(SPEC.short_hash) == 8
    assert int(SPEC.short_hash, 16) >= 0
    assert reordered.short_hash == SPEC.short_hash


@pytest.mark.parametrize(
    "changed",
    [
        SPEC.model_copy(update={"text_recipe_version": 2}),
        SPEC.model_copy(
            update={"model_revisions": SPEC.model_revisions | {"Qdrant/bm25": "c" * 40}}
        ),
        SPEC.model_copy(
            update={"model_revisions": SPEC.model_revisions | {"new/model": "d" * 40}}
        ),
    ],
    ids=["recipe", "revision", "added-model"],
)
def test_any_change_to_the_spec_changes_its_hash(changed: EmbeddingSpec) -> None:
    assert changed.short_hash != SPEC.short_hash
