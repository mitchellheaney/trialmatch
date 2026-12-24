"""Modal entrypoint for the agent service.

Run every command from apps/agent, in the TrialMatch workspace's profile.

Dev URL (hot reload):
    MODAL_PROFILE=trialmatch uv run modal serve modal_app.py
Deploy: CI on each push to main (.github/workflows/deploy-agent.yml)
Encoders smoke test (GPU):
    MODAL_PROFILE=trialmatch uv run modal run modal_app.py::smoke_test_encoders
Index sync now (also runs daily once deployed):
    MODAL_PROFILE=trialmatch uv run modal run modal_app.py::sync
TREC eval index: build it (safe to rerun), then restore and check it:
    MODAL_PROFILE=trialmatch uv run modal run modal_app.py::build_eval_index
    MODAL_PROFILE=trialmatch uv run modal run modal_app.py::check_eval_index
TREC eval: run notes through the pipeline, print metrics, cost and time
(add --refresh to ignore cached Claude replies):
    MODAL_PROFILE=trialmatch uv run modal run modal_app.py::eval_trec \
        --year 2021 --topics 10
"""

import logging
import subprocess
from pathlib import Path

import modal
from fastapi import FastAPI

from trialmatch_agent.encoders.remote import APP_NAME, RemoteEncoders
from trialmatch_agent.encoders.smoke_check import check_encoders
from trialmatch_agent.encoders.trial_text import TrialText

# uv_sync has no no_dev flag, and uv sync installs the dev group by default.
image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync(extra_options="--no-dev")
    .add_local_python_source("trialmatch_agent")
)

# torch and transformers live only here, so the API image and its cold starts
# stay small. Import modules that need them inside the GPU class only.
encoders_image = (
    modal.Image.debian_slim(python_version="3.13")
    .uv_sync(groups=["gpu"], extra_options="--no-dev")
    .add_local_python_source("trialmatch_agent")
)

# Qdrant Cloud runs v1.20.3, so the eval index runs the same server version.
_QDRANT_RELEASE = (
    "https://github.com/qdrant/qdrant/releases/download/v1.20.3/"
    "qdrant-x86_64-unknown-linux-musl.tar.gz"
)
_QDRANT_SHA256 = "3d0dc4b50492afa37fb4657a605211e86c8e4c9ba53f31161f72ed5c60fc24a2"
QDRANT_BINARY = Path("/usr/local/bin/qdrant")

# The binary layer comes before uv_sync so code changes never re-download it.
# The eval group (ranx and its numeric stack) is installed only here.
eval_image = (
    modal.Image.debian_slim(python_version="3.13")
    .apt_install("curl")
    .run_commands(
        f"curl -fsSL -o /tmp/qdrant.tar.gz {_QDRANT_RELEASE}",
        f"echo '{_QDRANT_SHA256}  /tmp/qdrant.tar.gz' | sha256sum -c -",
        f"tar -xzf /tmp/qdrant.tar.gz -C {QDRANT_BINARY.parent} qdrant",
        "rm /tmp/qdrant.tar.gz",
    )
    .uv_sync(groups=["eval"], extra_options="--no-dev")
    .add_local_python_source("trialmatch_agent")
)

weights_volume = modal.Volume.from_name(
    "trialmatch-model-weights", create_if_missing=True
)
WEIGHTS_DIR = Path("/model-weights")

# trec/ (topics, qrels), snapshot/ (CT.gov 2021 zips), qdrant/ (index snapshots),
# claude-cache/ (the eval's Claude replies).
eval_index_volume = modal.Volume.from_name(
    "trialmatch-eval-index", create_if_missing=True
)
EVAL_DIR = Path("/eval-index")

app = modal.App(APP_NAME, image=image)


@app.function(secrets=[modal.Secret.from_name("trialmatch-agent")])
@modal.asgi_app()
def api() -> FastAPI:
    from trialmatch_agent.api import app as fastapi_app

    return fastapi_app


# A T4 is Modal's cheapest GPU and its 16 GB holds all three BERT-base models
# (about 1.3 GB in fp32) with room for 512-token batches. Modal's default idle
# window (about 60 s) means nearly every user boots a T4; 5 minutes covers
# pasting a note after /match wakes it, the run, and a follow-up run.
@app.cls(
    gpu="T4",
    image=encoders_image,
    volumes={str(WEIGHTS_DIR): weights_volume},
    scaledown_window=300,
)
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


# The first run backfills every recruiting trial, so allow it hours; one
# container at a time means a slow run is never overlapped by the next one.
@app.function(
    schedule=modal.Cron("0 6 * * *"),
    secrets=[modal.Secret.from_name("trialmatch-agent")],
    timeout=6 * 60 * 60,
    max_containers=1,
)
def sync() -> None:
    """Sync the trials index with CT.gov, embedding on the Encoders GPU class."""
    from trialmatch_agent.sync import main

    main(RemoteEncoders(Encoders()))


# Downloads, BM25 and the local Qdrant run here; MedCPT runs on Encoders.
@app.function(
    image=eval_image,
    volumes={str(EVAL_DIR): eval_index_volume},
    cpu=4,
    memory=8192,
    timeout=2 * 60 * 60,
    max_containers=1,
)
def build_eval_index() -> None:
    """Build the TREC eval index and save it as a snapshot on the eval Volume."""
    from trialmatch_agent.encoders.bm25 import pinned_bm25
    from trialmatch_agent.evals.index import build_and_save, download_inputs

    tracks, parts = download_inputs(EVAL_DIR)
    eval_index_volume.commit()
    build_and_save(
        EVAL_DIR,
        tracks,
        parts,
        binary=QDRANT_BINARY,
        dense=RemoteEncoders(Encoders()),
        sparse=pinned_bm25(),
    )
    eval_index_volume.commit()


@app.function(
    image=eval_image,
    volumes={str(EVAL_DIR): eval_index_volume},
    cpu=2,
    memory=4096,
    timeout=30 * 60,
)
def check_eval_index() -> None:
    """Restore the eval index into a fresh Qdrant and log proof that it works."""
    from trialmatch_agent.evals.index import check_eval_index as check

    check(EVAL_DIR, binary=QDRANT_BINARY, dense=RemoteEncoders(Encoders()))


# Claude, not the CPU, bounds an eval; 4 CPUs keep BM25 and Qdrant off its path.
@app.function(
    image=eval_image,
    secrets=[modal.Secret.from_name("trialmatch-agent")],
    volumes={str(EVAL_DIR): eval_index_volume},
    cpu=4,
    memory=8192,
    timeout=60 * 60,
)
def run_eval(
    year: int, topics: int, refresh: bool, concurrency: int, git_sha: str | None
) -> str:
    """Run the TREC eval against the restored eval index; the EvalRun as JSON."""
    from trialmatch_agent.evals.harness import run_trec_eval

    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("trialmatch_agent.evals").setLevel(logging.INFO)
    encoders = RemoteEncoders(Encoders())
    try:
        run = run_trec_eval(
            EVAL_DIR,
            binary=QDRANT_BINARY,
            dense=encoders,
            reranker=encoders,
            year=year,
            topic_count=topics,
            refresh=refresh,
            concurrency=concurrency,
            git_sha=git_sha,
        )
    finally:
        # Keep the Claude replies this run paid for, even if it failed.
        eval_index_volume.commit()
    return run.model_dump_json()


@app.local_entrypoint()
def eval_trec(
    year: int = 2021, topics: int = 10, refresh: bool = False, concurrency: int = 2
) -> None:
    """Run the TREC eval on Modal, print its summary and save the run's JSON."""
    from trialmatch_agent.evals.harness import EvalRun, summary

    run = EvalRun.model_validate_json(
        run_eval.remote(year, topics, refresh, concurrency, _git_sha())
    )
    path = Path(__file__).parent / ".cache" / "evals" / f"{run.run_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(run.model_dump_json(indent=2))
    print(summary(run))
    print(f"\nfull run: {path}")


def _git_sha() -> str | None:
    # A -dirty suffix marks a run of code that no commit holds.
    result = subprocess.run(
        ["git", "describe", "--always", "--dirty", "--abbrev=40"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
    )
    return result.stdout.strip() or None


@app.local_entrypoint()
def smoke_test_encoders() -> None:
    """Run the encoder check against a Modal GPU and print the scores."""
    encoders = RemoteEncoders(Encoders())
    print(check_encoders(encoders, encoders).model_dump_json(indent=2))
