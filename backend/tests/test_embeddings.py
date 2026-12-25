"""Embedding service: input validation, text building, model loading, and real vectors.

Tests marked "real model" use the cached all-MiniLM-L6-v2 weights and are
skipped (never downloaded) if the cache is empty. Fetch them once with:
    python -m app.modules.ai.embeddings.download
"""

import threading
import time
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from app.modules.ai.embeddings.base import (
    EmbeddingInputError,
    EmbeddingModelUnavailableError,
    EmbeddingOutputError,
)
from app.modules.ai.embeddings.config import EmbeddingModelConfig
from app.modules.ai.embeddings import onnx_embedder
from app.modules.ai.embeddings.onnx_embedder import (
    DOWNLOAD_COMMAND,
    LENGTH_FILE,
    POOLING_FILE,
    OnnxEmbedder,
    load_onnx_model,
)
from app.modules.ai.embeddings.service import (
    MAX_BATCH,
    MAX_TEXT_CHARS,
    EmbeddingService,
    get_embedding_service,
)
from app.modules.ai.embeddings.text import JOB_TEXT_VERSION, RESUME_TEXT_VERSION, job_text, resume_text
from app.modules.jobs.models import Job, JobSkill
from app.modules.jobs.sample_jobs import NOTICE, SAMPLE_JOBS
from app.modules.profiles.schemas import (
    ProfileCertification,
    ProfileEducation,
    ProfileExperience,
    ProfilePersonal,
    ProfileProject,
    ProfileSkill,
    ProfileValue,
    StructuredProfile,
)

CONFIG = EmbeddingModelConfig.from_settings()
DIM = 384


# ---------- fakes (no model weights needed) ----------

class FakeModel:
    """Stands in for the ONNX model: deterministic unit vectors, word "tokens"."""

    max_tokens = 256

    def __init__(self, dimension=DIM, output=None):
        self.dimension = dimension
        self._output = output

    def embed(self, texts):
        if self._output is not None:
            return self._output
        rows = [np.random.default_rng(abs(hash(t)) % 2**32).standard_normal(self.dimension) for t in texts]
        rows = np.array(rows, dtype=np.float32)
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)

    def count_tokens(self, text):
        return len(text.split())


def fake_service(model=None, **config_changes) -> EmbeddingService:
    config = replace(CONFIG, **config_changes)
    return EmbeddingService(OnnxEmbedder(config, loader=lambda c, local: model or FakeModel()))


def value(text):
    return ProfileValue(value=text, origin="extracted")


def full_profile() -> StructuredProfile:
    return StructuredProfile(
        summary=value("Final-year student who enjoys building web APIs."),
        personal=ProfilePersonal(name=value("Asha Rao"), email=value("asha@example.com"),
                                 phone=value("+91 98765 43210"), github=value("github.com/asha")),
        skills=[
            ProfileSkill(name="Python", provenance="explicit"),
            ProfileSkill(name="Flask", provenance="inferred"),            # not accepted: excluded
            ProfileSkill(name="SQL", provenance="inferred_accepted"),
            ProfileSkill(name="Docker", provenance="candidate_added"),
        ],
        experience=[ProfileExperience(id="e1", origin="extracted", title="Backend Intern",
                                      organization="Acme", start_date="Jun 2024",
                                      description=["Built REST APIs."], skills=["FastAPI"])],
        projects=[ProfileProject(id="p1", origin="extracted", name="Job Tracker",
                                 description=["Tracks applications."], technologies=["React"],
                                 links=["https://github.com/asha/tracker"])],
        education=[ProfileEducation(id="d1", origin="extracted", institution="VIT", degree="B.Tech",
                                    field_of_study="Computer Science", score="8.9 CGPA")],
        certifications=[ProfileCertification(id="c1", origin="extracted", name="AWS Cloud Practitioner",
                                             issuer="Amazon Web Services", year="2024")],
    )


def job_like(title="Backend Developer", description="Build and maintain Python services.",
             skills=(("Python", "required"), ("Docker", "preferred"))):
    return SimpleNamespace(title=title, description=description,
                           skills=[SimpleNamespace(name=n, importance=i) for n, i in skills])


# ---------- input validation ----------

@pytest.mark.parametrize("texts", [
    [], "a plain string", b"bytes", None, 42, {"text": "x"},
    ["ok", ""], ["   \n\t"], [123], [None], ["x" * (MAX_TEXT_CHARS + 1)], ["a\x00b"],
    ["text"] * (MAX_BATCH + 1),
])
def test_invalid_text_input_rejected(texts):
    with pytest.raises(EmbeddingInputError):
        fake_service().embed_texts(texts)


def test_input_error_is_a_value_error():
    assert issubclass(EmbeddingInputError, ValueError)


@pytest.mark.parametrize("profile", [
    StructuredProfile(),                                          # empty
    StructuredProfile(personal=ProfilePersonal(name=value("Asha")),  # only personal data
                      skills=[ProfileSkill(name="Flask", provenance="inferred")]),  # + unaccepted skill
    "Python developer",                                           # not a profile
    None,
])
def test_resume_with_nothing_to_embed_rejected(profile):
    with pytest.raises(EmbeddingInputError):
        fake_service().embed_resume(profile)


def test_job_with_nothing_to_embed_rejected():
    with pytest.raises(EmbeddingInputError):
        fake_service().embed_job(job_like(title="", description="  ", skills=()))


# ---------- text building ----------

def test_resume_text_contents():
    text = resume_text(full_profile())
    assert text.splitlines()[0] == "Skills: Python, SQL, Docker."  # counted skills, listed first
    for expected in ["Summary: Final-year student", "Experience: Backend Intern at Acme. Built REST APIs. "
                     "Skills used: FastAPI.", "Project: Job Tracker. Tracks applications. Technologies: React.",
                     "Education: B.Tech in Computer Science at VIT.",
                     "Certification: AWS Cloud Practitioner (Amazon Web Services)."]:
        assert expected in text
    # Unaccepted inferred skills and personal details never reach the model.
    for absent in ["Flask", "Asha", "asha@example.com", "98765", "github.com", "8.9", "Jun 2024"]:
        assert absent not in text


def test_resume_text_skips_empty_entries():
    profile = StructuredProfile(skills=[ProfileSkill(name="Java", provenance="explicit")],
                                experience=[ProfileExperience(id="e", origin="candidate")],
                                projects=[ProfileProject(id="p", origin="candidate")],
                                education=[ProfileEducation(id="d", origin="candidate", score="80%")])
    assert resume_text(profile) == "Skills: Java."


def test_job_text_contents_and_sample_notice_removed():
    job = Job(title="Python Developer", description=NOTICE + "Write APIs for invoicing.",
              skills=[JobSkill(name="Python", importance="required"),
                      JobSkill(name="SQL", importance="required"),
                      JobSkill(name="Docker", importance="preferred")])
    assert job_text(job) == ("Python Developer\nRequired skills: Python, SQL.\n"
                             "Preferred skills: Docker.\nWrite APIs for invoicing.")


# ---------- model loading ----------

def test_model_loads_lazily_and_only_once_across_threads():
    calls = []

    def slow_loader(config, local_only):
        calls.append(local_only)
        time.sleep(0.2)
        return FakeModel()

    embedder = OnnxEmbedder(CONFIG, loader=slow_loader)
    assert not embedder.is_loaded and calls == []  # creating the service loads nothing
    threads = [threading.Thread(target=embedder.encode, args=(["text"],)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    embedder.encode(["again"])
    assert calls == [True]  # one load, from the local cache


def test_downloads_once_when_not_cached():
    calls = []

    def loader(config, local_only):
        calls.append(local_only)
        if local_only:
            raise OSError("not in cache")
        return FakeModel()

    embedder = OnnxEmbedder(replace(CONFIG, allow_download=True), loader=loader)
    embedder.encode(["a"])
    embedder.encode(["b"])
    assert calls == [True, False]  # cache miss, then one download; never again


def test_download_failure_is_reported():
    def loader(config, local_only):
        raise OSError("network unreachable")

    embedder = OnnxEmbedder(replace(CONFIG, allow_download=True), loader=loader)
    with pytest.raises(EmbeddingModelUnavailableError, match="Could not download"):
        embedder.encode(["a"])


def test_no_download_when_disabled(tmp_path):
    """Real loader, empty cache, downloads off: fails fast with instructions, fetches nothing."""
    config = replace(CONFIG, cache_dir=tmp_path / "models", allow_download=False)
    with pytest.raises(EmbeddingModelUnavailableError) as error:
        OnnxEmbedder(config).encode(["a"])
    assert DOWNLOAD_COMMAND in str(error.value)
    assert not any(p.is_file() for p in (tmp_path / "models").rglob("*"))


def test_unusable_model_files_are_not_downloaded_again():
    """A model that loads but is wrong (e.g. unexpected pooling) fails at once, with no download."""
    calls = []

    def loader(config, local_only):
        calls.append(local_only)
        raise EmbeddingModelUnavailableError("does not use mean pooling")

    with pytest.raises(EmbeddingModelUnavailableError, match="mean pooling"):
        OnnxEmbedder(replace(CONFIG, allow_download=True), loader=loader).encode(["a"])
    assert calls == [True]


def test_model_without_mean_pooling_rejected(tmp_path, monkeypatch):
    (tmp_path / "pooling.json").write_text('{"pooling_mode_cls_token": true}', encoding="utf-8")
    (tmp_path / "length.json").write_text('{"max_seq_length": 256}', encoding="utf-8")
    files = {POOLING_FILE: tmp_path / "pooling.json", LENGTH_FILE: tmp_path / "length.json"}
    monkeypatch.setattr(onnx_embedder, "_model_files", lambda config, local_only: files)
    with pytest.raises(EmbeddingModelUnavailableError, match="mean pooling"):
        load_onnx_model(CONFIG, True)


def test_texts_are_embedded_in_batches_of_the_configured_size():
    sizes = []

    class CountingModel(FakeModel):
        def embed(self, texts):
            sizes.append(len(texts))
            return super().embed(texts)

    vectors = fake_service(CountingModel(), batch_size=2).embed_texts(["a", "b", "c", "d", "e"])
    assert sizes == [2, 2, 1]
    assert vectors.shape == (5, DIM)


def test_wrong_model_dimension_rejected():
    with pytest.raises(EmbeddingModelUnavailableError, match="768-dimensional"):
        fake_service(FakeModel(dimension=768)).embed_texts(["a"])


@pytest.mark.parametrize("output", [
    np.zeros((1, 100), dtype=np.float32),            # wrong width
    np.zeros((2, DIM), dtype=np.float32),            # wrong row count
    np.full((1, DIM), np.nan, dtype=np.float32),     # NaN
    np.full((1, DIM), 0.5, dtype=np.float32),        # not unit length
])
def test_bad_model_output_rejected(output):
    with pytest.raises(EmbeddingOutputError):
        fake_service(FakeModel(output=output)).embed_texts(["a"])


def test_shared_service_is_a_single_instance():
    assert get_embedding_service() is get_embedding_service()


def test_model_version_documents_name_and_revision():
    assert CONFIG.model_name == "sentence-transformers/all-MiniLM-L6-v2"
    assert CONFIG.dimension == DIM
    assert CONFIG.model_version == f"all-MiniLM-L6-v2@{CONFIG.revision[:12]}+onnx"


# ---------- real model ----------

@pytest.fixture(scope="module")
def real():
    config = replace(CONFIG, allow_download=False)  # tests never download
    embedder = OnnxEmbedder(config)
    try:
        embedder.encode(["warm up"])
    except EmbeddingModelUnavailableError:
        pytest.skip(f"Embedding model not cached. Run: {DOWNLOAD_COMMAND}")
    return EmbeddingService(embedder)


def test_real_vectors_are_384_unit_float32(real):
    vectors = real.embed_texts(["Python backend developer", "Data analyst with SQL and Excel"])
    assert vectors.shape == (2, DIM)
    assert vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5)
    assert np.isfinite(vectors).all()


def test_real_output_is_consistent(real):
    text = "Frontend developer skilled in React and JavaScript"
    first, second = real.embed_texts([text]), real.embed_texts([text])
    assert np.allclose(first, second, atol=1e-6)                       # same call twice
    batch = real.embed_texts(["Something else entirely", text, "A third, much longer sentence about DevOps"])
    assert np.allclose(batch[1], first[0], atol=1e-5)                  # batching doesn't change it
    assert np.allclose(real.embed_texts([f"  {text}\n"]), first, atol=1e-6)  # surrounding spaces ignored
    assert not np.allclose(real.embed_texts(["Mechanical engineering"]), first, atol=1e-3)


def test_real_output_matches_after_reloading_model(real):
    reloaded = OnnxEmbedder(replace(CONFIG, allow_download=False))
    text = ["Machine learning intern with PyTorch"]
    assert np.allclose(reloaded.encode(text), real.embed_texts(text), atol=1e-5)


def test_real_resume_and_job_use_same_model(real):
    resume = real.embed_resume(full_profile())
    job = real.embed_job(job_like())
    assert resume.vector.shape == job.vector.shape == (DIM,)
    assert resume.model_version == job.model_version == CONFIG.model_version
    assert (resume.text_version, job.text_version) == (RESUME_TEXT_VERSION, JOB_TEXT_VERSION)
    assert not resume.vector.flags.writeable  # stored vectors can't be changed by accident


def test_real_sample_jobs_embed_in_one_batch(real):
    jobs = [job_like(j["title"], j["description"], [(s["name"], s["importance"]) for s in j["skills"]])
            for j in SAMPLE_JOBS]
    embeddings = real.embed_jobs(jobs)
    vectors = np.stack([e.vector for e in embeddings])
    assert vectors.shape == (len(SAMPLE_JOBS), DIM)
    assert len({v.tobytes() for v in vectors}) == len(SAMPLE_JOBS)  # all different
    assert not any(e.truncated for e in embeddings)  # sample listings fit within the model's limit


def test_real_truncation_is_flagged(real):
    assert real.embed_text("Python developer").truncated is False
    assert real.embed_text("Python developer with Django experience. " * 60).truncated is True


def test_real_model_is_reused_not_reloaded(real):
    calls = []

    def counting_loader(config, local_only):
        calls.append(local_only)
        return load_onnx_model(config, local_only)

    embedder = OnnxEmbedder(replace(CONFIG, allow_download=False), loader=counting_loader)
    for text in ["one", "two", "three"]:
        embedder.encode([text])
    embedder.count_tokens("four")
    assert calls == [True]
