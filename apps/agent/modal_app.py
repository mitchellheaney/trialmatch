"""Modal entrypoint for the agent service.

Dev:    uv run modal serve modal_app.py   (hot-reloading dev URL)
Deploy: uv run modal deploy modal_app.py
Encoders smoke test (GPU): uv run modal run modal_app.py::smoke_test_encoders
"""

from collections.abc import Sequence
from pathlib import Path

import modal
from fastapi import FastAPI

from trialmatch_agent.encoders.smoke_check import check_encoders
from trialmatch_agent.encoders.trial_text import TrialText

image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync()
    .add_local_python_source("trialmatch_agent")
)

# torch and transformers live only here, so the API image and its cold starts
# stay small. Import modules that need them inside the GPU class only.
encoders_image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync(groups=["gpu"])
    .add_local_python_source("trialmatch_agent")
)

weights_volume = modal.Volume.from_name(
    "trialmatch-model-weights", create_if_missing=True
)
WEIGHTS_DIR = Path("/model-weights")

app = modal.App("trialmatch-agent", image=image)


@app.function()
@modal.asgi_app()
def api() -> FastAPI:
    from trialmatch_agent.api import app as fastapi_app

    return fastapi_app


# A T4 is Modal's cheapest GPU and its 16 GB holds all three BERT-base models
# (about 1.3 GB in fp32) with room for 512-token batches.
@app.cls(gpu="T4", image=encoders_image, volumes={str(WEIGHTS_DIR): weights_volume})
class Encoders:
    """MedCPT on a GPU: article and query vectors and cross-encoder scores."""

    @modal.enter()
    def load_models(self) -> None:
        """Download any weights the volume lacks, then load all three models."""
        from trialmatch_agent.encoders.medcpt import MedCPT

        self.medcpt = MedCPT.load(WEIGHTS_DIR, device="cuda")
        weights_volume.commit()

    @modal.method()
    def embed_trials(self, texts: list[TrialText]) -> list[list[float]]:
        """One 768-d MedCPT article vector per trial."""
        return self.medcpt.embed_trials(texts)

    @modal.method()
    def embed_queries(self, queries: list[str]) -> list[list[float]]:
        """One 768-d MedCPT query vector per query."""
        return self.medcpt.embed_queries(queries)

    @modal.method()
    def rerank(self, query: str, documents: list[str]) -> list[float]:
        """One MedCPT cross-encoder score per document."""
        return self.medcpt.rerank(query, documents)


class RemoteEncoders:
    """The Encoders class called over Modal, as a DenseEncoder and a Reranker."""

    def __init__(self) -> None:
        self._encoders = Encoders()

    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        """One article vector per trial, computed on the GPU class."""
        return self._encoders.embed_trials.remote(list(texts))

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """One query vector per query, computed on the GPU class."""
        return self._encoders.embed_queries.remote(list(queries))

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        """One cross-encoder score per document, computed on the GPU class."""
        return self._encoders.rerank.remote(query, list(documents))


@app.local_entrypoint()
def smoke_test_encoders() -> None:
    """Run the encoder check against a Modal GPU and print the scores."""
    encoders = RemoteEncoders()
    print(check_encoders(encoders, encoders).model_dump_json(indent=2))
