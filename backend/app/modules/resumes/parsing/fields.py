"""Rule-based extraction of contact details, education, experience, projects
and certifications. Every value is copied from the text; when a rule isn't
sure, the field stays empty rather than guessing.
"""

import re

from app.modules.resumes.parsing.schemas import (
    CertificationEntry,
    EducationEntry,
    Evidence,
    ExperienceEntry,
    PersonalInfo,
    ProjectEntry,
    TextValue,
)
from app.modules.resumes.parsing.sections import Section, match_heading
from app.modules.resumes.parsing.skills import find_skill_names
from app.modules.resumes.parsing.text import is_bullet, strip_bullet

# ---------- shared patterns ----------

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Indian mobile numbers (+91 optional) and general international numbers.
PHONE = re.compile(r"(?<![\w+])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)|\+\d{1,3}[\s-]?\d[\d\s-]{7,13}\d")
URL = re.compile(
    r"(?:https?://)?(?:www\.)?[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|in|io|dev|me|org|net|app|co|ai|tech|site|xyz)"
    r"(?:/[^\s,|()]*)?",
    re.IGNORECASE,
)
YEAR = r"(?:19|20)\d{2}"
MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
         r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
DATE = rf"(?:{MONTH}\.?[\s,'-]*(?:{YEAR}|'?\d{{2}})|\d{{1,2}}/{YEAR}|{YEAR})"
ONGOING = r"(?:Present|Current|Currently|Now|Ongoing|Till\s+Date|To\s+Date|Expected\s+" + YEAR + ")"
DATE_RANGE = re.compile(rf"({DATE})\s*(?:-|–|—|to|till|until)\s*({DATE}|{ONGOING})", re.IGNORECASE)
SINGLE_DATE = re.compile(rf"\b({DATE})\b", re.IGNORECASE)

SEPARATORS = re.compile(r"\s+[|–—]\s+|\s+-\s+|\s*\|\s*|,\s+")


def _evidence(section: str, lines: list[str]) -> Evidence:
    return Evidence(section=section, text="\n".join(lines))


def _segments(line: str) -> list[str]:
    return [part.strip(" .:-") for part in SEPARATORS.split(line) if part.strip(" .:-")]


def _blocks(lines: list[str]) -> list[list[str]]:
    """Group a section's lines into entries.

    A new entry starts at a non-bullet line that follows bullet lines, after a
    blank line, or when a second date range appears in a header.
    """
    blocks: list[list[str]] = []
    current: list[str] = []
    had_bullets = False
    for line in lines:
        if not line:
            if current:
                blocks.append(current)
            current, had_bullets = [], False
            continue
        header_line = not is_bullet(line)
        new_dates = header_line and DATE_RANGE.search(line) and any(
            DATE_RANGE.search(l) for l in current if not is_bullet(l)
        )
        if current and header_line and (had_bullets or new_dates):
            blocks.append(current)
            current, had_bullets = [], False
        current.append(line)
        had_bullets = had_bullets or is_bullet(line)
    if current:
        blocks.append(current)
    return blocks


# ---------- personal information ----------

def _looks_like_name(line: str) -> bool:
    if not (3 <= len(line) <= 40) or match_heading(line):
        return False
    words = line.replace(".", " ").split()
    if not 2 <= len(words) <= 4:
        return False
    if any(not re.fullmatch(r"[A-Za-z][A-Za-z'-]*", w) for w in words):
        return False
    return all(w[0].isupper() for w in words)


def extract_personal(sections: list[Section]) -> PersonalInfo:
    info = PersonalInfo()
    header = sections[0] if sections and sections[0].key == "header" else None

    if header:
        for line in header.lines[:5]:  # the name is at the very top, if anywhere
            if _looks_like_name(line):
                info.name = TextValue(value=line, evidence=_evidence("header", [line]))
                break

    # Contact details may appear anywhere; header lines are checked first.
    ordered = ([header] if header else []) + [s for s in sections if s is not header]
    for section in ordered:
        for line in section.lines:
            if info.email is None and (m := EMAIL.search(line)):
                info.email = TextValue(value=m.group(0), evidence=_evidence(section.key, [line]))
            if info.phone is None and (m := PHONE.search(line)):
                info.phone = TextValue(value=m.group(0).strip(), evidence=_evidence(section.key, [line]))
            for m in URL.finditer(EMAIL.sub(" ", line)):
                url = m.group(0).rstrip("/.")
                low = url.lower()
                value = TextValue(value=url, evidence=_evidence(section.key, [line]))
                if "linkedin.com/" in low:
                    info.linkedin = info.linkedin or value
                elif "github.com/" in low and section is header:
                    info.github = info.github or value
                elif section is header and value.value not in {v.value for v in info.other_links}:
                    info.other_links.append(value)
    return info


def extract_summary(section: Section) -> TextValue | None:
    lines = [l for l in section.lines if l]
    if not lines:
        return None
    return TextValue(value=" ".join(strip_bullet(l) for l in lines), evidence=_evidence(section.key, lines))


# ---------- education ----------

DEGREE = re.compile(
    r"\b(?:B\.?\s?Tech|B\.?\s?E\b\.?|B\.?\s?Sc|B\.?\s?C\.?\s?A|B\.?\s?Com|B\.?\s?B\.?\s?A|B\.?\s?Arch|"
    r"M\.?\s?Tech|M\.?\s?E\b\.?|M\.?\s?Sc|M\.?\s?C\.?\s?A|MBA|M\.?\s?B\.?\s?A|M\.?\s?Com|Ph\.?\s?D|"
    r"Bachelor(?:'s)?(?:\s+of\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)?|Master(?:'s)?(?:\s+of\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)?|"
    r"Diploma|Higher\s+Secondary(?:\s+Certificate)?|Senior\s+Secondary|Secondary\s+School(?:\s+Certificate)?|"
    r"HSC|SSC|Class\s?(?:XII|X|10|12)(?:th)?|(?:10|12)th(?:\s+(?:Grade|Standard|Class))?|Intermediate)\b"
)
INSTITUTION = re.compile(
    r"\b(?:University|College|Institute|School|Academy|Vidyalaya|Vidyapeeth|Polytechnic|"
    r"IIT|NIT|IIIT|BITS|Mahavidyalaya)\b",
    re.IGNORECASE,
)
SCORE = re.compile(
    r"(?:CGPA|GPA|CPI|SGPA)\s*[:\-]?\s*\d{1,2}(?:\.\d{1,2})?(?:\s*/\s*\d{1,2}(?:\.\d+)?)?|"
    r"\d{1,2}(?:\.\d{1,2})?\s*(?:/\s*10\s*)?(?:CGPA|GPA|CPI)|\d{2,3}(?:\.\d{1,2})?\s?%",
    re.IGNORECASE,
)
BOARD = re.compile(r"CBSE|ICSE|ISC|IB|IGCSE|NIOS|State Board|[A-Z][a-z]+ State Board", re.IGNORECASE)
FIELD_AFTER_DEGREE = re.compile(r"\b(?:in|of)\s+([A-Z][A-Za-z&.\s]+?)(?=\s*(?:[,|(–—-]|\d|$))")


def _education_entry(lines: list[str]) -> EducationEntry:
    entry = EducationEntry(evidence=_evidence("education", lines))
    for line in lines:
        plain = strip_bullet(line)
        if entry.degree is None and (m := DEGREE.search(plain)):
            entry.degree = m.group(0).strip()
            rest = plain[m.end():]
            if f := FIELD_AFTER_DEGREE.search(rest):
                entry.field_of_study = f.group(1).strip()
            elif (
                (paren := re.match(r"\s*\(([^)]+)\)", rest))
                and not SCORE.search(paren.group(1))
                and not BOARD.fullmatch(paren.group(1).strip())
            ):
                entry.field_of_study = paren.group(1).strip()
        if entry.institution is None:
            for segment in _segments(plain):
                if INSTITUTION.search(segment) and not DEGREE.fullmatch(segment):
                    entry.institution = re.sub(rf"\s*\(?{YEAR}.*$", "", segment).strip(" ,") or None
                    break
        if entry.score is None and (m := SCORE.search(plain)):
            entry.score = m.group(0).strip()
        if entry.end_year is None:
            if m := DATE_RANGE.search(plain):
                start, end = m.group(1), m.group(2)
                entry.start_year = re.search(YEAR, start).group(0) if re.search(YEAR, start) else start
                entry.end_year = re.search(YEAR, end).group(0) if re.search(YEAR, end) else end
            elif years := re.findall(rf"(?<!\d){YEAR}(?!\d)", plain):
                entry.end_year = years[-1]
    return entry


def extract_education(section: Section) -> list[EducationEntry]:
    entries: list[list[str]] = []
    current: list[str] = []
    has_degree = has_institution = False
    for line in section.lines:
        if not line:
            continue
        line_degree = bool(DEGREE.search(line))
        line_institution = bool(INSTITUTION.search(line))
        if current and ((line_degree and has_degree) or (line_institution and has_institution)):
            entries.append(current)
            current, has_degree, has_institution = [], False, False
        current.append(line)
        has_degree = has_degree or line_degree
        has_institution = has_institution or line_institution
    if current:
        entries.append(current)
    parsed = [_education_entry(lines) for lines in entries]
    return [e for e in parsed if e.degree or e.institution]


# ---------- experience ----------

ROLE = re.compile(
    r"\b(?:Intern|Internship|Engineer|Developer|Analyst|Manager|Associate|Trainee|Consultant|"
    r"Designer|Lead|Scientist|Assistant|Fellow|Volunteer|Researcher|Architect|Administrator|"
    r"Programmer|Tester|Specialist|Coordinator|Executive|Apprentice|Member|Head|Mentor|Tutor)s?\b",
    re.IGNORECASE,
)


def _split_title_org(header: str) -> tuple[str | None, str | None]:
    """Only split when the pattern is clear; otherwise leave both empty."""
    m = re.match(r"(.+?)\s+(?:at|@)\s+(.+)", header)
    if m and ROLE.search(m.group(1)):
        return m.group(1).strip(), m.group(2).strip()
    parts = _segments(header)
    if len(parts) == 2:
        first_role, second_role = bool(ROLE.search(parts[0])), bool(ROLE.search(parts[1]))
        if first_role and not second_role:
            return parts[0], parts[1]
        if second_role and not first_role:
            return parts[1], parts[0]
    if len(parts) == 1 and ROLE.search(parts[0]):
        return parts[0], None
    return None, None


def extract_experience(section: Section) -> list[ExperienceEntry]:
    entries = []
    for block in _blocks(section.lines):
        entry = ExperienceEntry(evidence=_evidence(section.key, block))
        headers = []
        for line in block:
            if is_bullet(line):
                entry.description.append(strip_bullet(line))
                continue
            if entry.start_date is None and (m := DATE_RANGE.search(line)):
                entry.start_date, entry.end_date = m.group(1).strip(), m.group(2).strip()
                line = (line[:m.start()] + line[m.end():]).strip(" |,–—-()")
            if line:
                headers.append(line)
        for header in headers:
            title, organization = _split_title_org(header)
            if title and entry.title is None:
                entry.title = title
                entry.organization = entry.organization or organization
            elif organization is None and entry.organization is None and entry.title and not ROLE.search(header):
                entry.organization = _segments(header)[0] if _segments(header) else None
        if entry.title is None and len(headers) >= 2:
            # e.g. "Acme Corp" then "Software Intern": the line with a role word is the title
            role_lines = [h for h in headers if ROLE.search(h)]
            if len(role_lines) == 1:
                entry.title = _segments(role_lines[0])[0]
                others = [h for h in headers if h is not role_lines[0]]
                entry.organization = _segments(others[0])[0] if others else None
        # Remaining header lines that aren't title/org are kept as description.
        for header in headers:
            if header not in (entry.title, entry.organization) and not (
                entry.title and entry.title in header
            ):
                entry.description.append(header)
        entry.skills = find_skill_names(block, section.key)
        entries.append(entry)
    return entries


# ---------- projects ----------

def extract_projects(section: Section) -> list[ProjectEntry]:
    entries = []
    for block in _blocks(section.lines):
        entry = ProjectEntry(evidence=_evidence(section.key, block))
        for index, line in enumerate(block):
            plain = strip_bullet(line)
            entry.links.extend(
                u.group(0).rstrip("/.") for u in URL.finditer(plain)
                if u.group(0).rstrip("/.") not in entry.links
            )
            if index == 0 and not is_bullet(line):
                name = URL.sub("", DATE_RANGE.sub("", plain))
                name = re.split(r"\s+[|–—]\s+|\s*\|\s*|\s+-\s+|:\s", name)[0].strip(" -|,:()")
                entry.name = name or None
            elif URL.sub("", plain).strip(" :-|"):
                entry.description.append(plain)
        entry.technologies = find_skill_names(block, section.key)
        entries.append(entry)
    return entries


# ---------- certifications ----------

ISSUERS = [
    "Coursera", "Udemy", "NPTEL", "edX", "Amazon Web Services", "AWS", "Google", "Microsoft",
    "Oracle", "Cisco", "IBM", "HackerRank", "Infosys Springboard", "Infosys", "Great Learning",
    "LinkedIn Learning", "freeCodeCamp", "Meta", "Simplilearn", "Scaler", "GeeksforGeeks",
    "Udacity", "DataCamp", "Kaggle", "Salesforce", "Red Hat", "CompTIA", "Postman", "MongoDB",
    "Swayam", "Internshala", "Forage", "Cisco Networking Academy",
]
_ISSUER_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(i) for i in sorted(ISSUERS, key=len, reverse=True)) + r")\b"
)


def extract_certifications(section: Section) -> list[CertificationEntry]:
    entries = []
    for line in section.lines:
        plain = strip_bullet(line)
        if not plain:
            continue
        year_match = re.findall(rf"(?<!\d){YEAR}(?!\d)", plain)
        issuers = [m.group(1) for m in _ISSUER_PATTERN.finditer(plain)]
        issuer = max(issuers, key=len) if issuers else None
        name = re.sub(rf"[\s(,|–—-]*{MONTH}?\.?\s*(?<!\d){YEAR}(?!\d)[\s)]*", " ", plain)
        name = re.sub(r"\s+", " ", name).strip(" -|,()–—")
        if issuer:
            # "AWS Cloud Practitioner - Amazon Web Services" -> name without the issuer part
            parts = re.split(r"\s+[-–—|]\s+|\s*\|\s*|,\s+", name)
            if len(parts) > 1 and parts[-1].strip(" ()").lower() in {issuer.lower(), f"by {issuer}".lower()}:
                name = " - ".join(parts[:-1]).strip()
        entries.append(
            CertificationEntry(
                name=name or plain,
                issuer=issuer,
                year=year_match[-1] if year_match else None,
                evidence=_evidence(section.key, [line]),
            )
        )
    return entries
