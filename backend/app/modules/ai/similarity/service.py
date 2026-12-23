"""Cosine similarity between a resume embedding and a job embedding (PRD FR-MAT-02).

    cosine(a, b) = (a · b) / (|a| × |b|)        always between -1 and 1

     1  same direction: the texts mean much the same thing
     0  orthogonal: unrelated
    -1  opposite direction (rare for text embeddings)

This is only the *semantic* component of a match. It measures how related the
texts are; it is not a hiring probability, and it is not yet combined with the
skill-based component (FR-MAT-03/04).

Computed in float64, so the same inputs always give the same score (FR-MAT-12).
"""

from dataclasses import dataclass
from numbers import Real

import numpy as np

from app.modules.ai.embeddings.service import Embedding

# How far floating-point rounding may push a result past -1 or 1 before it is
# treated as a bug rather than rounding noise. Results within it are clipped.
FLOAT_TOLERANCE = 1e-6


class SimilarityInputError(ValueError):
    """A vector (or score) is missing, malformed, or cannot be compared."""


def _as_vector(values, name: str) -> np.ndarray:
    if values is None or isinstance(values, (str, bytes)):
        raise SimilarityInputError(f"The {name} vector must be a list or array of numbers")
    try:
        vector = np.asarray(values)
    except (TypeError, ValueError) as error:  # e.g. rows of different lengths
        raise SimilarityInputError(f"The {name} vector is not a flat list of numbers") from error
    if vector.dtype == np.bool_ or not (np.issubdtype(vector.dtype, np.integer)
                                         or np.issubdtype(vector.dtype, np.floating)):
        raise SimilarityInputError(f"The {name} vector must contain real numbers only")
    if vector.ndim != 1:
        raise SimilarityInputError(f"The {name} vector must be one-dimensional, got shape {vector.shape}")
    if vector.size == 0:
        raise SimilarityInputError(f"The {name} vector is empty")
    vector = vector.astype(np.float64)
    if not np.isfinite(vector).all():
        raise SimilarityInputError(f"The {name} vector contains NaN or infinite values")
    largest = np.abs(vector).max()
    if largest == 0:
        raise SimilarityInputError(f"The {name} vector has zero magnitude, so it has no direction")
    # Scaling by the largest value leaves the direction (and so the cosine)
    # unchanged, but stops huge or tiny values from overflowing to inf or 0.
    return vector / largest


def cosine_similarity(a, b) -> float:
    """Cosine similarity of two equal-length vectors, in [-1, 1]."""
    first, second = _as_vector(a, "first"), _as_vector(b, "second")
    if first.shape != second.shape:
        raise SimilarityInputError(
            f"The vectors have different dimensions: {first.size} and {second.size}"
        )
    score = float(np.dot(first, second) / (np.linalg.norm(first) * np.linalg.norm(second)))
    if not -1 - FLOAT_TOLERANCE <= score <= 1 + FLOAT_TOLERANCE:  # impossible unless something is broken
        raise ArithmeticError(f"Cosine similarity out of range: {score}")
    return min(1.0, max(-1.0, score))  # remove tiny rounding overshoot, e.g. 1.0000000002


def to_percent_scale(cosine: float) -> float:
    """Map a cosine score to 0-100, unrounded (for calculations such as hybrid scoring).

    Negative scores (opposite or unrelated) become 0, so that 0 means "not
    related" rather than a linear mapping where unrelated texts would show 50.
    """
    if isinstance(cosine, bool) or not isinstance(cosine, Real) or not np.isfinite(cosine):
        raise SimilarityInputError("The cosine score must be a finite number")
    if not -1 - FLOAT_TOLERANCE <= cosine <= 1 + FLOAT_TOLERANCE:
        raise SimilarityInputError(f"A cosine score must be between -1 and 1, got {cosine}")
    return min(1.0, max(0.0, float(cosine))) * 100


def to_display_score(cosine: float) -> float:
    """The 0-100 score rounded to one decimal, for display.

    Always keep the original cosine as well; this is for display only.
    """
    return round(to_percent_scale(cosine), 1)


@dataclass(frozen=True)
class SemanticSimilarity:
    cosine: float        # the original score, in [-1, 1]
    model_version: str   # the embedding model both vectors came from

    @property
    def display_score(self) -> float:
        return to_display_score(self.cosine)


def compare_embeddings(resume: Embedding, job: Embedding) -> SemanticSimilarity:
    """Compare two results of the embedding service. Both must come from the same model."""
    for name, item in (("resume", resume), ("job", job)):
        if not isinstance(item, Embedding):
            raise SimilarityInputError(f"The {name} must be an Embedding from the embedding service")
    if resume.model_version != job.model_version:
        raise SimilarityInputError(
            f"Embeddings from different models cannot be compared: "
            f"{resume.model_version} and {job.model_version}"
        )
    return SemanticSimilarity(cosine=cosine_similarity(resume.vector, job.vector),
                              model_version=resume.model_version)
