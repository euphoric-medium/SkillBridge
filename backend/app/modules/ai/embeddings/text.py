"""Build the text that represents a resume profile or a job for embedding.

The model only reads the first ~256 tokens, so the most matching-relevant
content comes first. Personal details (name, email, phone, links) are left out:
they say nothing about fit, and they are personal data.

Changing what goes into these texts changes the embeddings, so bump the
matching *_TEXT_VERSION whenever you change a builder.
"""

from collections.abc import Iterable
from typing import Protocol

from app.modules.jobs.sample_jobs import NOTICE as SAMPLE_NOTICE
from app.modules.profiles.schemas import COUNTED_PROVENANCES, StructuredProfile

RESUME_TEXT_VERSION = "resume-text-1"
JOB_TEXT_VERSION = "job-text-1"


class _JobSkill(Protocol):
    name: str
    importance: str


class JobLike(Protocol):
    title: str
    description: str
    skills: Iterable[_JobSkill]


def _join(parts: Iterable[str | None], sep: str = " ") -> str:
    return sep.join(p.strip() for p in parts if p and p.strip())


def resume_text(profile: StructuredProfile) -> str:
    # Only skills that count as the candidate's own: unaccepted inferred skills are excluded (D-33).
    skills = [s.name for s in profile.skills if s.provenance in COUNTED_PROVENANCES]
    lines = []
    if skills:
        lines.append("Skills: " + ", ".join(skills) + ".")
    if profile.summary:
        lines.append("Summary: " + profile.summary.value)
    for e in profile.experience:
        role = _join([e.title, f"at {e.organization}" if e.organization else None])
        lines.append(_entry("Experience", role, e.description, "Skills used", e.skills))
    for p in profile.projects:
        lines.append(_entry("Project", p.name, p.description, "Technologies", p.technologies))
    for ed in profile.education:
        study = _join([ed.degree, f"in {ed.field_of_study}" if ed.field_of_study else None,
                       f"at {ed.institution}" if ed.institution else None])
        lines.append(f"Education: {study}." if study else None)
    for c in profile.certifications:
        lines.append(_join(["Certification:", c.name, f"({c.issuer})" if c.issuer else None]) + ".")
    return "\n".join(line for line in lines if line)


def _entry(label: str, heading: str | None, details: list[str], list_label: str, items: list[str]) -> str | None:
    """"Experience: Intern at Acme. Built APIs. Skills used: Python." or None if the entry is empty."""
    body = _join([f"{heading}." if heading else None, *details,
                  f"{list_label}: {', '.join(items)}." if items else None])
    return f"{label}: {body}" if body else None


def job_text(job: JobLike) -> str:
    required = [s.name for s in job.skills if s.importance == "required"]
    preferred = [s.name for s in job.skills if s.importance == "preferred"]
    description = (job.description or "").removeprefix(SAMPLE_NOTICE)  # the notice says nothing about the job
    return "\n".join(part for part in [
        _join([job.title]),
        "Required skills: " + ", ".join(required) + "." if required else None,
        "Preferred skills: " + ", ".join(preferred) + "." if preferred else None,
        _join([description]),
    ] if part)
