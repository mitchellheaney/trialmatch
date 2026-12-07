"""MedCPT on torch: the article and query encoders and the cross-encoder.

Needs the `gpu` dependency group, which only the Modal GPU image installs.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from itertools import batched
from pathlib import Path
from typing import Any, NamedTuple, Self

import torch
from transformers import (
    AutoModel,
    AutoModelForSequenceClassification,
    AutoTokenizer,
    PreTrainedModel,
    PreTrainedTokenizerBase,
)

from trialmatch_agent.encoders.model_downloads import download_pinned_model
from trialmatch_agent.encoders.pinned_models import (
    ARTICLE_ENCODER,
    CROSS_ENCODER,
    QUERY_ENCODER,
    PinnedModel,
)
from trialmatch_agent.encoders.trial_text import TrialText

ARTICLE_MAX_TOKENS = 512
QUERY_MAX_TOKENS = 64
CROSS_MAX_TOKENS = 512
_BATCH_SIZE = 32


class _LoadedModel(NamedTuple):
    tokenizer: PreTrainedTokenizerBase
    model: PreTrainedModel


class MedCPT:
    """MedCPT's three models on one device; satisfies DenseEncoder and Reranker."""

    def __init__(
        self,
        article: _LoadedModel,
        query: _LoadedModel,
        cross: _LoadedModel,
        device: torch.device,
    ) -> None:
        self._article = article
        self._query = query
        self._cross = cross
        self._device = device

    @classmethod
    def load(cls, weights_dir: Path, device: str) -> Self:
        """Download any missing weights into weights_dir, then load all three."""
        torch_device = torch.device(device)

        def load_one(pinned: PinnedModel, model_class: Any) -> _LoadedModel:
            path = download_pinned_model(pinned, weights_dir)
            model = model_class.from_pretrained(path).to(torch_device).eval()
            return _LoadedModel(AutoTokenizer.from_pretrained(path), model)

        return cls(
            article=load_one(ARTICLE_ENCODER, AutoModel),
            query=load_one(QUERY_ENCODER, AutoModel),
            cross=load_one(CROSS_ENCODER, AutoModelForSequenceClassification),
            device=torch_device,
        )

    def embed_trials(self, texts: Sequence[TrialText]) -> list[list[float]]:
        """One 768-d article vector per trial, from its title and body as a pair."""
        vectors: list[list[float]] = []
        for batch in batched(texts, _BATCH_SIZE, strict=False):
            encoded = self._article.tokenizer(
                [text.title for text in batch],
                [text.body for text in batch],
                truncation=True,
                padding=True,
                max_length=ARTICLE_MAX_TOKENS,
                return_tensors="pt",
            )
            vectors += self._cls_vectors(self._article.model, encoded)
        return vectors

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """One 768-d query vector per query."""
        vectors: list[list[float]] = []
        for batch in batched(queries, _BATCH_SIZE, strict=False):
            encoded = self._query.tokenizer(
                list(batch),
                truncation=True,
                padding=True,
                max_length=QUERY_MAX_TOKENS,
                return_tensors="pt",
            )
            vectors += self._cls_vectors(self._query.model, encoded)
        return vectors

    def rerank(self, query: str, documents: Sequence[str]) -> list[float]:
        """One cross-encoder logit per document; higher is a better match."""
        scores: list[float] = []
        for batch in batched(documents, _BATCH_SIZE, strict=False):
            encoded = self._cross.tokenizer(
                [query] * len(batch),
                list(batch),
                truncation=True,
                padding=True,
                max_length=CROSS_MAX_TOKENS,
                return_tensors="pt",
            )
            with self._inference():
                logits = self._cross.model(**encoded.to(self._device)).logits
            scores += logits.squeeze(dim=1).float().cpu().tolist()
        return scores

    def _cls_vectors(self, model: PreTrainedModel, encoded: Any) -> list[list[float]]:
        with self._inference():
            hidden = model(**encoded.to(self._device)).last_hidden_state
        # MedCPT's encoders are trained to use the [CLS] token as the embedding.
        vectors: list[list[float]] = hidden[:, 0, :].float().cpu().tolist()
        return vectors

    @contextmanager
    def _inference(self) -> Iterator[None]:
        # fp16 autocast on CUDA for tensor-core speed; autocast keeps LayerNorm
        # and softmax in fp32.
        on_cuda = self._device.type == "cuda"
        with (
            torch.inference_mode(),
            torch.autocast("cuda", dtype=torch.float16, enabled=on_cuda),
        ):
            yield
