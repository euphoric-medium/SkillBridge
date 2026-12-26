"""qa-eval-2: qa-eval-1 plus fixed labels for the 12 new sample jobs."""

from evaluation import dataset as dev_dataset
from evaluation.quality_audit import candidates as qa1
from evaluation.quality_audit import candidates_v2 as qa2
from evaluation.quality_audit.compare_catalogue import all_jobs
from app.modules.jobs.sample_jobs import SAMPLE_JOBS


def test_qa_eval_1_labels_are_unchanged():
    for new, old in zip(qa2.RESUMES, qa1.RESUMES, strict=True):
        assert new.id == old.id and new.text == old.text
        assert {j: v for j, v in new.labels.items() if j not in qa2.NEW_JOB_IDS} == old.labels


def test_new_labels_only_cover_new_jobs_and_known_candidates():
    ids = {r.id for r in qa1.RESUMES}
    catalogue = {j["external_id"] for j in SAMPLE_JOBS}
    assert set(qa2.NEW_JOB_IDS) <= catalogue and len(qa2.NEW_JOB_IDS) == 12
    for cid, labels in qa2.NEW_JOB_LABELS.items():
        assert cid in ids
        assert set(labels) <= set(qa2.NEW_JOB_IDS)
        assert all(v in (1, 2, 3) for v in labels.values())  # 0 is never written out


def test_backend_rule_revisions():
    for cid in ("q04", "q05", "q08"):
        assert qa2.NEW_JOB_LABELS[cid]["sample-026"] == 2
        assert qa2.NEW_JOB_LABELS[cid]["sample-025"] == 2


def test_embedded_job_cannot_be_relevant():
    assert max(r.labels.get("sample-032", 0) for r in qa2.RESUMES) < qa2.RELEVANT_THRESHOLD


def test_comparison_catalogue_extends_the_evaluation_catalogue():
    jobs = [j.id for j in all_jobs()]
    assert len(jobs) == 32
    assert jobs[:20] == [j.id for j in dev_dataset.jobs()]
