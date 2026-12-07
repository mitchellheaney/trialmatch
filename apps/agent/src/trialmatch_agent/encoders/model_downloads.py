"""Download a pinned model's files, reusing whatever is already cached."""

from pathlib import Path

from huggingface_hub import snapshot_download

from trialmatch_agent.encoders.pinned_models import PinnedModel


def download_pinned_model(model: PinnedModel, cache_dir: Path | None = None) -> Path:
    """The local folder holding model's files at its pinned revision.

    Fetches only files missing from cache_dir (the default Hugging Face cache
    when None); a fully cached model makes no network call.
    """
    return Path(
        snapshot_download(
            model.repo_id,
            revision=model.revision,
            allow_patterns=list(model.files),
            cache_dir=cache_dir,
        )
    )
