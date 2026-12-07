"""The one place model revisions are pinned, with the files each model needs."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

CommitSha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{40}$")]


class PinnedModel(BaseModel):
    """A Hugging Face model repo fixed at one commit."""

    model_config = ConfigDict(frozen=True)

    repo_id: str
    revision: CommitSha
    files: tuple[str, ...]


ARTICLE_ENCODER = PinnedModel(
    repo_id="ncbi/MedCPT-Article-Encoder",
    revision="d05a736da4bb84ee4057b7f7999485be6ed85465",
    files=("*.json", "vocab.txt", "model.safetensors"),
)
QUERY_ENCODER = PinnedModel(
    repo_id="ncbi/MedCPT-Query-Encoder",
    revision="d83a36cc6b8e3a5c5e9d9d6ba156808c1643dcbc",
    files=("*.json", "vocab.txt", "model.safetensors"),
)
CROSS_ENCODER = PinnedModel(
    repo_id="ncbi/MedCPT-Cross-Encoder",
    revision="71caf65d4927987813984f54c284405a13fcca49",
    # This repo publishes no safetensors file.
    files=("*.json", "vocab.txt", "pytorch_model.bin"),
)
BM25 = PinnedModel(
    repo_id="Qdrant/bm25",
    revision="22b8d2af71a76161e18dd432d2cee0eefa66e412",
    files=("english.txt",),
)

MEDCPT_MODELS = (ARTICLE_ENCODER, QUERY_ENCODER, CROSS_ENCODER)

# The models whose vectors are stored in, or searched against, the trials
# collection. The cross-encoder only rescores results, so changing it needs no
# re-embed.
INDEX_MODELS = (ARTICLE_ENCODER, QUERY_ENCODER, BM25)
