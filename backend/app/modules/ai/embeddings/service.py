"""Embedding service: validated text in, 384-dimensional vectors out.

Use `get_embedding_service()`: it returns one shared service for the whole
process, so the model is loaded once, and resumes and jobs are always embedded
by the same model (PRD FR-MAT-01).

Embedding is slow (CPU model inference): call it from background work, never
inside an HTTP request (PRD NFR-PERF-01).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.modules.ai.embeddings.base import Embedder, EmbeddingInputError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.sentence_transformer import SentenceTransformerEmbedder
from app.modules.ai.embeddings.text import (
    JOB_TEXT_VERSION,
    RESUME_TEXT_VERSION,
    JobLike,
    job_text,
    resume_text,
)
from app.modules.profiles.schemas import StructuredProfile

MAX_TEXT_CHARS = 20_000  # far beyond what the model reads; stops absurd inputs early
MAX_BATCH = 1_000


@dataclass(frozen=True)
class Embedding:
    vector: np.ndarray   # shape (dimension,), float32, unit length; read-only
    model_version: str   # e.g. "all-MiniLM-L6-v2@1110a243fdf4" (FR-CAT-05)
    text_version: str    # which text builder produced the input ("custom" for raw text)
    truncated: bool      # True if the text was longer than the model reads


class EmbeddingService:
    def __init__(self, embedder: Embedder):
        self._embedder = embedder

    @property
    def model_version(self) -> str:
        return self._embedder.model_version

    @property
    def dimension(self) -> int:
        return self._embedder.dimension

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Embed raw texts. Returns shape (len(texts), dimension)."""
        return self._embedder.encode(_validated(texts))

    def embed_text(self, text: str, text_version: str = "custom") -> Embedding:
        return self._embed_many([text], text_version)[0]

    def embed_resume(self, profile: StructuredProfile) -> Embedding:
        if not isinstance(profile, StructuredProfile):
            raise EmbeddingInputError("Expected a StructuredProfile")
        text = resume_text(profile)
        if not text.strip():
            raise EmbeddingInputError("The profile has no skills, experience, projects or education to embed")
        return self._embed_many([text], RESUME_TEXT_VERSION)[0]

    def embed_job(self, job: JobLike) -> Embedding:
        return self.embed_jobs([job])[0]

    def embed_jobs(self, jobs: Sequence[JobLike]) -> list[Embedding]:
        """Embed many jobs in batches (much faster than one at a time)."""
        texts = []
        for job in jobs:
            text = job_text(job)
            if not text.strip():
                raise EmbeddingInputError("A job has no title, skills or description to embed")
            texts.append(text)
        return self._embed_many(texts, JOB_TEXT_VERSION)

    def _embed_many(self, texts: list[str], text_version: str) -> list[Embedding]:
        vectors = self.embed_texts(texts)
        vectors.setflags(write=False)
        limit = self._embedder.max_tokens
        return [
            Embedding(vector=vector, model_version=self.model_version, text_version=text_version,
                      truncated=self._embedder.count_tokens(text) > limit)
            for text, vector in zip(texts, vectors, strict=True)
        ]


def _validated(texts: Sequence[str]) -> list[str]:
    if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence):
        raise EmbeddingInputError("Expected a list of texts")
    if not texts:
        raise EmbeddingInputError("Nothing to embed: the list of texts is empty")
    if len(texts) > MAX_BATCH:
        raise EmbeddingInputError(f"At most {MAX_BATCH} texts can be embedded at once")
    cleaned = []
    for position, text in enumerate(texts):
        if not isinstance(text, str):
            raise EmbeddingInputError(f"Text {position} is not a string")
        text = text.strip()
        if not text:
            raise EmbeddingInputError(f"Text {position} is empty")
        if len(text) > MAX_TEXT_CHARS:
            raise EmbeddingInputError(f"Text {position} is longer than {MAX_TEXT_CHARS} characters")
        if "\x00" in text:
            raise EmbeddingInputError(f"Text {position} contains a null character")
        cleaned.append(text)
    return cleaned


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """The one shared service (and model) for this process."""
    return EmbeddingService(SentenceTransformerEmbedder(EmbeddingModelConfig.from_settings()))
