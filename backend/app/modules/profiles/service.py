"""Profile review business logic: reading, saving and confirming profile revisions.

Key rules (PRD FR-REV-*):
- Revision 1 is the parser's output and is never changed. Every save creates
  the next revision; nothing is overwritten (also enforced by a DB trigger).
- Skill provenance is decided HERE, from the original extraction, never from
  the client: only the parser can make a skill "explicit", and an inferred
  skill becomes "inferred_accepted" only when the candidate accepts it.
- Saving edits to a confirmed revision creates a new, unconfirmed revision.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.profiles.schemas import (
    ConfirmationStatus,
    Origin,
    ProfileCertification,
    ProfileEducation,
    ProfileExperience,
    ProfileOut,
    ProfilePersonal,
    ProfileProject,
    ProfileSkill,
    ProfileUpdate,
    ProfileValue,
    RevisionSummary,
    SkillProvenance,
    StructuredProfile,
)
from app.modules.resumes import service as resume_service
from app.modules.resumes.models import ProfileRevision, Resume, ResumeStatus
from app.modules.resumes.parsing.schemas import ParsedResume, TextValue
from app.modules.resumes.parsing.skill_catalog import canonical_skill
from app.modules.users.models import User

SOURCE_EXTRACTION = "extraction"
SOURCE_CANDIDATE = "candidate"


class ProfileNotReadyError(Exception):
    """The resume has no profile yet (still processing, or extraction failed)."""

    def __init__(self, status: str):
        self.status = status


class RevisionConflictError(Exception):
    """The edits were based on a revision that is no longer the latest one."""

    def __init__(self, latest: int):
        self.latest = latest


class RevisionNotFoundError(Exception):
    pass


class InvalidProfileEditError(Exception):
    """A rule that needs the stored profile to check (e.g. unknown entry id)."""

    def __init__(self, loc: list, message: str):
        self.loc = loc
        self.message = message


# ---------- reading ----------

def _value(item: TextValue | None) -> ProfileValue | None:
    if item is None:
        return None
    return ProfileValue(value=item.value, origin=Origin.EXTRACTED, evidence=item.evidence)


def profile_from_extraction(parsed: ParsedResume) -> StructuredProfile:
    """Present the parser's raw output (revision 1) as a reviewable profile.

    Entry ids are derived from their position ("education-0"), which is stable
    because revision 1 never changes.
    """
    def extracted(prefix: str, index: int) -> dict:
        return {"id": f"{prefix}-{index}", "origin": Origin.EXTRACTED}

    skills = [
        ProfileSkill(name=s.name, provenance=SkillProvenance.EXPLICIT, evidence=s.evidence)
        for s in parsed.skills.explicit
    ] + [
        ProfileSkill(
            name=s.name,
            provenance=SkillProvenance.INFERRED_ACCEPTED if s.accepted else SkillProvenance.INFERRED,
            inferred_from=s.inferred_from, reason=s.reason, evidence=s.evidence,
        )
        for s in parsed.skills.inferred
    ]
    p = parsed.personal
    return StructuredProfile(
        summary=_value(parsed.summary),
        personal=ProfilePersonal(
            name=_value(p.name), email=_value(p.email), phone=_value(p.phone),
            linkedin=_value(p.linkedin), github=_value(p.github),
            other_links=[_value(link) for link in p.other_links],
        ),
        education=[ProfileEducation(**e.model_dump(exclude={"evidence"}), evidence=e.evidence,
                                    **extracted("education", i)) for i, e in enumerate(parsed.education)],
        experience=[ProfileExperience(**e.model_dump(exclude={"evidence"}), evidence=e.evidence,
                                      **extracted("experience", i)) for i, e in enumerate(parsed.experience)],
        projects=[ProfileProject(**e.model_dump(exclude={"evidence"}), evidence=e.evidence,
                                 **extracted("project", i)) for i, e in enumerate(parsed.projects)],
        certifications=[ProfileCertification(**e.model_dump(exclude={"evidence"}), evidence=e.evidence,
                                             **extracted("certification", i))
                        for i, e in enumerate(parsed.certifications)],
        skills=skills,
    )


def profile_of(revision: ProfileRevision) -> StructuredProfile:
    if revision.source == SOURCE_EXTRACTION:
        return profile_from_extraction(ParsedResume.model_validate(revision.data))
    return StructuredProfile.model_validate(revision.data)


def _revisions_query(resume: Resume):
    return select(ProfileRevision).where(ProfileRevision.resume_id == resume.id)


def _latest(db: Session, resume: Resume) -> ProfileRevision | None:
    return db.scalar(_revisions_query(resume).order_by(ProfileRevision.revision_number.desc()).limit(1))


def _revision(db: Session, resume: Resume, number: int) -> ProfileRevision | None:
    return db.scalar(_revisions_query(resume).where(ProfileRevision.revision_number == number))


def summarise(revision: ProfileRevision) -> RevisionSummary:
    return RevisionSummary(
        revision_number=revision.revision_number,
        source=revision.source,
        method_version=revision.method_version,
        status=ConfirmationStatus.CONFIRMED if revision.confirmed_at else ConfirmationStatus.UNCONFIRMED,
        confirmed_at=revision.confirmed_at,
        created_at=revision.created_at,
    )


def _ready_resume(db: Session, owner: User, resume_id: uuid.UUID, lock: bool = False) -> Resume:
    resume = resume_service.get_resume(db, owner, resume_id)  # 404 unless the caller owns it
    if lock:
        # Serialise saves/confirmations for this resume (two tabs saving at once).
        db.execute(select(Resume.id).where(Resume.id == resume.id).with_for_update())
    if resume.status != ResumeStatus.EXTRACTED.value:
        raise ProfileNotReadyError(resume.status)
    return resume


def _out(resume: Resume, revision: ProfileRevision, latest_number: int) -> ProfileOut:
    return ProfileOut(
        resume_id=str(resume.id),
        revision=summarise(revision),
        is_latest=revision.revision_number == latest_number,
        profile=profile_of(revision),
    )


def get_profile(db: Session, owner: User, resume_id: uuid.UUID, number: int | None = None) -> ProfileOut:
    resume = _ready_resume(db, owner, resume_id)
    latest = _latest(db, resume)
    if latest is None:
        raise ProfileNotReadyError(resume.status)
    revision = latest if number is None else _revision(db, resume, number)
    if revision is None:
        raise RevisionNotFoundError
    return _out(resume, revision, latest.revision_number)


def latest_revision(db: Session, owner: User, resume_id: uuid.UUID) -> tuple[Resume, ProfileRevision]:
    """The caller's resume and its latest Profile Revision (used by matching).

    Raises ResumeNotFoundError (not the caller's) or ProfileNotReadyError.
    """
    resume = _ready_resume(db, owner, resume_id)
    latest = _latest(db, resume)
    if latest is None:
        raise ProfileNotReadyError(resume.status)
    return resume, latest


def list_revisions(db: Session, owner: User, resume_id: uuid.UUID) -> list[RevisionSummary]:
    resume = _ready_resume(db, owner, resume_id)
    rows = db.scalars(_revisions_query(resume).order_by(ProfileRevision.revision_number))
    return [summarise(r) for r in rows]


# ---------- saving ----------

def _keep_or_replace(new: str | None, old: ProfileValue | None) -> ProfileValue | None:
    """Unchanged values keep their origin and evidence; changed ones become the candidate's."""
    if new is None:
        return None
    if old is not None and old.value == new:
        return old
    return ProfileValue(value=new, origin=Origin.CANDIDATE)


def _merge_entries(section: str, inputs: list, base_entries: list, model, list_fields=()) -> list:
    base_by_id = {entry.id: entry for entry in base_entries}
    seen: set[str] = set()
    merged = []
    for index, item in enumerate(inputs):
        values = item.model_dump(exclude={"id"})
        for name in list_fields:  # skills/technologies use canonical names
            values[name] = list(dict.fromkeys(canonical_skill(v) for v in values[name]))
        if item.id is None:
            merged.append(model(**values, id=uuid.uuid4().hex, origin=Origin.CANDIDATE))
            continue
        if item.id in seen:
            raise InvalidProfileEditError(["body", section, index, "id"], "This entry appears twice.")
        seen.add(item.id)
        base = base_by_id.get(item.id)
        if base is None:
            raise InvalidProfileEditError(
                ["body", section, index, "id"], "Unknown entry id. Leave id empty to add a new entry.")
        changed = any(getattr(base, key) != value for key, value in values.items())
        merged.append(model(**values, id=base.id, origin=base.origin, evidence=base.evidence,
                            edited=base.edited or changed))
    return merged


def _merge_skills(update: ProfileUpdate, original: StructuredProfile) -> list[ProfileSkill]:
    from_resume = {skill.name.lower(): skill for skill in original.skills}
    result: list[ProfileSkill] = []
    seen: set[str] = set()
    for index, item in enumerate(update.skills):
        name = canonical_skill(item.name)
        key = name.lower()
        if key in seen:
            raise InvalidProfileEditError(["body", "skills", index, "name"], f'"{name}" is listed twice.')
        seen.add(key)
        extracted = from_resume.get(key)
        is_suggestion = extracted is not None and extracted.provenance in (
            SkillProvenance.INFERRED, SkillProvenance.INFERRED_ACCEPTED)
        if item.accepted and not is_suggestion:
            raise InvalidProfileEditError(
                ["body", "skills", index, "accepted"],
                f'"{name}" is not a suggested (inferred) skill, so it cannot be accepted.')
        if extracted is not None and extracted.provenance == SkillProvenance.EXPLICIT:
            result.append(extracted)  # written in the resume: keeps its evidence
        elif is_suggestion:
            result.append(extracted.model_copy(update={
                "provenance": SkillProvenance.INFERRED_ACCEPTED if item.accepted else SkillProvenance.INFERRED,
            }))
        else:
            result.append(ProfileSkill(name=name, provenance=SkillProvenance.CANDIDATE_ADDED))
    return result


def build_profile(update: ProfileUpdate, base: StructuredProfile, original: StructuredProfile) -> StructuredProfile:
    """Apply a candidate's edits to `base`. Provenance comes from `base`/`original` only."""
    personal = update.personal
    base_links = {link.value: link for link in base.personal.other_links}
    return StructuredProfile(
        summary=_keep_or_replace(update.summary, base.summary),
        personal=ProfilePersonal(
            name=_keep_or_replace(personal.name, base.personal.name),
            email=_keep_or_replace(str(personal.email) if personal.email else None, base.personal.email),
            phone=_keep_or_replace(personal.phone, base.personal.phone),
            linkedin=_keep_or_replace(personal.linkedin, base.personal.linkedin),
            github=_keep_or_replace(personal.github, base.personal.github),
            other_links=[_keep_or_replace(link, base_links.get(link)) for link in dict.fromkeys(personal.other_links)],
        ),
        education=_merge_entries("education", update.education, base.education, ProfileEducation),
        experience=_merge_entries("experience", update.experience, base.experience, ProfileExperience, ("skills",)),
        projects=_merge_entries("projects", update.projects, base.projects, ProfileProject, ("technologies",)),
        certifications=_merge_entries("certifications", update.certifications, base.certifications,
                                      ProfileCertification),
        skills=_merge_skills(update, original),
    )


def save_profile(db: Session, owner: User, resume_id: uuid.UUID, update: ProfileUpdate) -> tuple[ProfileOut, bool]:
    """Save edits as a new revision. Returns (profile, created); no-op edits create nothing."""
    resume = _ready_resume(db, owner, resume_id, lock=True)
    latest = _latest(db, resume)
    if latest is None:
        raise ProfileNotReadyError(resume.status)
    if update.base_revision != latest.revision_number:
        raise RevisionConflictError(latest.revision_number)

    base = profile_of(latest)
    original = profile_of(_revision(db, resume, 1))
    new_profile = build_profile(update, base, original)
    if new_profile == base:
        db.rollback()  # release the lock
        return _out(resume, latest, latest.revision_number), False

    revision = ProfileRevision(
        resume_id=resume.id,
        revision_number=latest.revision_number + 1,
        source=SOURCE_CANDIDATE,
        method_version=latest.method_version,  # the extraction this profile descends from
        data=new_profile.model_dump(mode="json"),
    )
    db.add(revision)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # someone else saved revision n+1 first
        raise RevisionConflictError(latest.revision_number + 1)
    db.refresh(revision)
    return _out(resume, revision, revision.revision_number), True


def confirm_profile(db: Session, owner: User, resume_id: uuid.UUID, revision_number: int) -> ProfileOut:
    """Mark the latest revision as confirmed by the candidate. Changes no profile content."""
    resume = _ready_resume(db, owner, resume_id, lock=True)
    latest = _latest(db, resume)
    if latest is None:
        raise ProfileNotReadyError(resume.status)
    if revision_number != latest.revision_number:
        raise RevisionConflictError(latest.revision_number)
    if latest.confirmed_at is None:  # confirming twice is harmless
        latest.confirmed_at = datetime.now(UTC)
        db.commit()
        db.refresh(latest)
    else:
        db.rollback()
    return _out(resume, latest, latest.revision_number)
