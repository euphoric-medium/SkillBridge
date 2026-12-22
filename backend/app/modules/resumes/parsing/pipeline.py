"""The parsing pipeline: cleaned text -> sections -> structured ParsedResume."""

from app.modules.resumes.parsing import fields
from app.modules.resumes.parsing.schemas import ParsedResume
from app.modules.resumes.parsing.sections import split_sections
from app.modules.resumes.parsing.skills import extract_skills

# Sections that are recognised (so their text isn't mixed into others) but
# not turned into structured fields yet.
_NOT_STRUCTURED_YET = {"achievements", "activities", "languages", "interests", "publications"}


def parse_resume(text: str, warnings: list[str] | None = None) -> ParsedResume:
    """Parse already-cleaned resume text (see text.clean_text)."""
    lines = text.split("\n")
    sections = split_sections(lines)
    found = [s.key for s in sections if s.key != "header"]

    result = ParsedResume(
        sections_found=list(dict.fromkeys(found)),
        personal=fields.extract_personal(sections),
        skills=extract_skills(sections),
        warnings=list(warnings or []),
    )
    for section in sections:
        if section.key == "summary" and result.summary is None:
            result.summary = fields.extract_summary(section)
        elif section.key == "education":
            result.education.extend(fields.extract_education(section))
        elif section.key == "experience":
            result.experience.extend(fields.extract_experience(section))
        elif section.key == "projects":
            result.projects.extend(fields.extract_projects(section))
        elif section.key == "certifications":
            result.certifications.extend(fields.extract_certifications(section))

    for key, label in [("education", "Education"), ("skills", "Skills"),
                       ("experience", "Experience"), ("projects", "Projects")]:
        if key not in found:
            result.warnings.append(f"No '{label}' section heading was found.")
    if result.personal.name is None:
        result.warnings.append("The candidate's name could not be identified.")
    ignored = sorted(set(found) & _NOT_STRUCTURED_YET)
    if ignored:
        result.warnings.append("Not structured yet: " + ", ".join(ignored) + ".")
    return result
