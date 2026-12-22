"""The embedding adapter interface (PRD NFR-MNT-02) and its errors.

Business code depends only on `Embedder`, never on sentence-transformers
directly, so the model or library can be swapped without touching callers.
"""

from typing import Protocol

import numpy as np


class EmbeddingError(Exception):
    """Base class for embedding failures."""


class EmbeddingInputError(EmbeddingError, ValueError):
    """The text given to embed is empty or invalid."""


class EmbeddingModelUnavailableError(EmbeddingError):
    """The model could not be loaded (not downloaded yet, offline, or broken files)."""


class EmbeddingOutputError(EmbeddingError):
    """The model returned vectors of the wrong shape or with invalid numbers."""


class Embedder(Protocol):
    @property
    def model_version(self) -> str:
        """Identifies the exact model, so stored embeddings can be checked later (FR-CAT-05)."""

    @property
    def dimension(self) -> int: ...

    @property
    def max_tokens(self) -> int:
        """Longer texts are cut to this many tokens by the model."""

    def encode(self, texts: list[str]) -> np.ndarray:
        """One unit-length float32 row per text: shape (len(texts), dimension)."""

    def count_tokens(self, text: str) -> int: ...
