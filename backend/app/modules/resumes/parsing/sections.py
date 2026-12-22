"""Split resume lines into sections by recognising common headings.

A heading is a short line such as "EDUCATION", "Technical Skills:" or
"Projects". "Skills: Python, Java" (heading and content on one line) is also
recognised. Text before the first heading goes into the "header" section,
which usually holds the name and contact details.
"""

import re
from dataclasses import dataclass, field

SECTION_HEADINGS: dict[str, list[str]] = {
    "summary": [
        "summary", "profile", "professional summary", "profile summary", "career objective",
        "objective", "about me", "about", "career summary",
    ],
    "education": [
        "education", "academic background", "academics", "academic details",
        "educational qualifications", "educational qualification", "academic qualifications",
        "qualifications", "education details", "academic profile",
    ],
    "skills": [
        "skills", "technical skills", "key skills", "core skills", "skills and tools",
        "technologies", "tech stack", "technical proficiency", "core competencies",
        "tools and technologies", "skill set", "skillset", "technical expertise", "it skills",
        "programming skills", "computer skills",
    ],
    "experience": [
        "experience", "work experience", "professional experience", "employment",
        "employment history", "internships", "internship", "work history",
        "internship experience", "experience and internships", "industrial experience",
        "relevant experience",
    ],
    "projects": [
        "projects", "academic projects", "personal projects", "key projects", "project work",
        "major projects", "projects undertaken", "technical projects",
    ],
    "certifications": [
        "certifications", "certificates", "certification", "licenses and certifications",
        "courses and certifications", "certifications and courses", "courses", "online courses",
        "training and certifications", "trainings",
    ],
    "achievements": [
        "achievements", "awards", "honors", "honours", "accomplishments",
        "awards and achievements", "achievements and awards",
    ],
    "activities": [
        "extracurricular activities", "extra curricular activities", "activities",
        "positions of responsibility", "leadership", "volunteering", "volunteer experience",
    ],
    "languages": ["languages", "languages known"],
    "interests": ["interests", "hobbies", "hobbies and interests"],
    "publications": ["publications", "research"],
}

_ALIAS_TO_SECTION = {
    alias: key for key, aliases in SECTION_HEADINGS.items() for alias in aliases
}
_MAX_HEADING_WORDS = 5


@dataclass
class Section:
    key: str
    heading: str | None  # the heading line as written, None for "header"
    lines: list[str] = field(default_factory=list)


def _normalise(text: str) -> str:
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def match_heading(line: str) -> tuple[str, str] | None:
    """Return (section key, remaining content) if the line is a heading."""
    if not line or line.startswith("•"):
        return None
    # "Skills: Python, Java" -> heading "Skills" + content "Python, Java"
    if ":" in line:
        before, after = line.split(":", 1)
        key = _ALIAS_TO_SECTION.get(_normalise(before))
        if key and len(before.split()) <= _MAX_HEADING_WORDS:
            return key, after.strip()
    if len(line) > 45 or len(line.split()) > _MAX_HEADING_WORDS:
        return None
    key = _ALIAS_TO_SECTION.get(_normalise(line))
    return (key, "") if key else None


def split_sections(lines: list[str]) -> list[Section]:
    sections = [Section(key="header", heading=None)]
    for line in lines:
        found = match_heading(line)
        if found and found[1] and sections[-1].key == "skills" and found[0] != "skills":
            found = None  # e.g. "Languages: Java, C" is a label inside the Skills section
        if found:
            key, rest = found
            sections.append(Section(key=key, heading=line))
            if rest:
                sections[-1].lines.append(rest)
        else:
            sections[-1].lines.append(line)
    return sections
