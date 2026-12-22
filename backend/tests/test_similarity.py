"""Cosine similarity: maths, validation, display scale, and use with real embeddings."""

import math
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from app.modules.ai.embeddings.base import EmbeddingModelUnavailableError
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings.sentence_transformer import DOWNLOAD_COMMAND, SentenceTransformerEmbedder
from app.modules.ai.embeddings.service import Embedding, EmbeddingService
from app.modules.ai.similarity.service import (
    SemanticSimilarity,
    SimilarityInputError,
    compare_embeddings,
    cosine_similarity,
    to_display_score,
)

RNG = np.random.default_rng(7)


def unit(dim=384):
    v = RNG.standard_normal(dim)
    return v / np.linalg.norm(v)


# ---------- the maths ----------

def test_identical_vectors_score_one():
    v = unit()
    assert cosine_similarity(v, v) == pytest.approx(1.0)
    assert cosine_similarity([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def test_same_direction_different_length_scores_one():
    assert cosine_similarity([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)


def test_different_vectors():
    # [1, 0] vs [1, 1]: 45 degrees apart -> cos 45° = 0.7071
    assert cosine_similarity([1, 0], [1, 1]) == pytest.approx(math.sqrt(0.5))
    score = cosine_similarity(unit(), unit())
    assert -1 < score < 1


def test_orthogonal_vectors_score_zero():
    assert cosine_similarity([1, 0, 0], [0, 1, 0]) == pytest.approx(0.0, abs=1e-12)
    assert cosine_similarity([2, 3], [-3, 2]) == pytest.approx(0.0, abs=1e-12)


def test_opposite_vectors_score_minus_one():
    v = unit()
    assert cosine_similarity(v, -v) == pytest.approx(-1.0)
    assert cosine_similarity([1, 2], [-5, -10]) == pytest.approx(-1.0)


def test_symmetric():
    a, b = unit(), unit()
    assert cosine_similarity(a, b) == pytest.approx(cosine_similarity(b, a))


def test_result_is_a_plain_float_in_range():
    for _ in range(200):
        score = cosine_similarity(unit(), unit())
        assert type(score) is float and -1.0 <= score <= 1.0
    # Parallel float32 vectors can round to just above 1; the result is clipped.
    v = np.full(384, 0.1, dtype=np.float32)
    assert cosine_similarity(v, v * 3) <= 1.0


def test_accepts_lists_ints_float32_and_float64():
    expected = cosine_similarity([1.0, 2.0, 2.0], [2.0, 1.0, 2.0])
    assert cosine_similarity([1, 2, 2], [2, 1, 2]) == pytest.approx(expected)
    assert cosine_similarity(np.array([1, 2, 2], dtype=np.float32),
                             np.array([2, 1, 2], dtype=np.float64)) == pytest.approx(expected)


def test_extreme_magnitudes_do_not_overflow_or_underflow():
    assert cosine_similarity([1e200, 1e200], [1e200, 0]) == pytest.approx(math.sqrt(0.5))
    assert cosine_similarity([1e-200, 1e-200], [1e-200, 0]) == pytest.approx(math.sqrt(0.5))


def test_deterministic():
    a, b = unit(), unit()
    assert cosine_similarity(a, b) == cosine_similarity(a.copy(), b.copy())


# ---------- validation ----------

@pytest.mark.parametrize(("a", "b"), [
    ([1, 2, 3], [1, 2]),
    (unit(384), unit(768)),
    ([1], [1, 1]),
])
def test_different_dimensions_rejected(a, b):
    with pytest.raises(SimilarityInputError, match="different dimensions"):
        cosine_similarity(a, b)


@pytest.mark.parametrize(("a", "b"), [([0, 0, 0], [1, 2, 3]), ([1, 2, 3], [0.0, 0.0, 0.0]),
                                      (np.zeros(384), np.zeros(384))])
def test_zero_vectors_rejected(a, b):
    with pytest.raises(SimilarityInputError, match="zero magnitude"):
        cosine_similarity(a, b)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
@pytest.mark.parametrize("position", ["first", "second"])
def test_nan_and_infinite_values_rejected(bad, position):
    good, broken = [1.0, 2.0, 3.0], [1.0, bad, 3.0]
    a, b = (broken, good) if position == "first" else (good, broken)
    with pytest.raises(SimilarityInputError, match=f"{position} vector contains NaN or infinite"):
        cosine_similarity(a, b)


@pytest.mark.parametrize(("a", "match"), [
    ([], "empty"),
    (np.array([]), "empty"),
    (None, "list or array"),
    ("0.1, 0.2", "list or array"),
    (b"\x00\x01", "list or array"),
    ([[1, 2], [3, 4]], "one-dimensional"),
    (np.float64(1.0), "one-dimensional"),
    ([[1, 2], [3]], "flat list"),
    (["a", "b"], "real numbers"),
    ([True, False], "real numbers"),
    ([1 + 2j, 3], "real numbers"),
])
def test_malformed_vectors_rejected(a, match):
    with pytest.raises(SimilarityInputError, match=match):
        cosine_similarity(a, [1.0, 2.0])


def test_input_error_is_a_value_error():
    assert issubclass(SimilarityInputError, ValueError)


# ---------- display scale ----------

@pytest.mark.parametrize(("cosine", "display"), [
    (1.0, 100.0), (0.5, 50.0), (0.73456, 73.5), (0.0, 0.0), (-0.4, 0.0), (-1.0, 0.0),
    (1.0000000001, 100.0),  # rounding noise is tolerated
])
def test_display_score(cosine, display):
    assert to_display_score(cosine) == display


@pytest.mark.parametrize("bad", [1.5, -1.2, math.nan, math.inf, None, "0.5", True])
def test_display_score_rejects_invalid(bad):
    with pytest.raises(SimilarityInputError):
        to_display_score(bad)


def test_original_cosine_kept_alongside_display_score():
    result = SemanticSimilarity(cosine=-0.25, model_version="m@1")
    assert result.cosine == -0.25 and result.display_score == 0.0


# ---------- comparing embedding-service results ----------

def emb(vector, model_version="all-MiniLM-L6-v2@1110a243fdf4"):
    return Embedding(vector=np.asarray(vector, dtype=np.float32), model_version=model_version,
                     text_version="custom", truncated=False)


def test_compare_embeddings():
    result = compare_embeddings(emb([1, 0]), emb([1, 1]))
    assert result.cosine == pytest.approx(math.sqrt(0.5))
    assert result.display_score == 70.7
    assert result.model_version == "all-MiniLM-L6-v2@1110a243fdf4"


def test_compare_embeddings_from_different_models_rejected():
    with pytest.raises(SimilarityInputError, match="different models"):
        compare_embeddings(emb([1, 0]), emb([1, 0], model_version="other-model@abc"))


@pytest.mark.parametrize("bad", [[1.0, 0.0], np.array([1.0, 0.0]), None,
                                 SimpleNamespace(vector=np.array([1.0]), model_version="m")])
def test_compare_embeddings_requires_embedding_objects(bad):
    with pytest.raises(SimilarityInputError, match="must be an Embedding"):
        compare_embeddings(bad, emb([1, 0]))


# ---------- with the real embedding model ----------

@pytest.fixture(scope="module")
def real():
    embedder = SentenceTransformerEmbedder(replace(EmbeddingModelConfig.from_settings(), allow_download=False))
    try:
        embedder.encode(["warm up"])
    except EmbeddingModelUnavailableError:
        pytest.skip(f"Embedding model not cached. Run: {DOWNLOAD_COMMAND}")
    return EmbeddingService(embedder)


def job(title, description, skills):
    return SimpleNamespace(title=title, description=description,
                           skills=[SimpleNamespace(name=s, importance="required") for s in skills])


def test_related_job_scores_higher_than_unrelated(real):
    """PRD AC-MAT-12(b): the semantic component is higher for a related job."""
    resume = real.embed_text("Skills: Python, FastAPI, PostgreSQL, REST APIs, Docker.\n"
                             "Experience: Backend Intern. Built REST APIs in Python.")
    related = real.embed_job(job("Backend Developer (Python)",
                                 "Build and maintain Python REST APIs backed by PostgreSQL.",
                                 ["Python", "SQL"]))
    unrelated = real.embed_job(job("Pastry Chef",
                                   "Bake breads, cakes and desserts for a busy hotel kitchen.",
                                   ["Baking"]))
    close, far = compare_embeddings(resume, related), compare_embeddings(resume, unrelated)
    assert close.cosine > far.cosine
    assert close.display_score > far.display_score
    assert -1.0 <= far.cosine <= close.cosine <= 1.0


def test_identical_text_scores_one_with_real_model(real):
    text = "Frontend developer with React and CSS"
    assert compare_embeddings(real.embed_text(text), real.embed_text(text)).cosine == pytest.approx(1.0, abs=1e-5)
