"""Unit tests for text extraction and the deterministic parsing pipeline (no database)."""

import pytest

from app.modules.resumes.parsing.extractors import (
    ExtractionFailure,
    FailureCode,
    extract_docx,
    extract_pdf,
)
from app.modules.resumes.parsing.pipeline import parse_resume
from app.modules.resumes.parsing.schemas import Evidence
from app.modules.resumes.parsing.text import clean_text
from tests import resume_files as files


def parse(text: str):
    cleaned = clean_text(text)
    return cleaned, parse_resume(cleaned)


def all_evidence(obj):
    """Every Evidence object anywhere inside the parsed result."""
    if isinstance(obj, Evidence):
        yield obj
    elif isinstance(obj, list):
        for item in obj:
            yield from all_evidence(item)
    elif hasattr(obj, "__dict__") and hasattr(obj, "model_fields"):
        for name in type(obj).model_fields:
            yield from all_evidence(getattr(obj, name))


@pytest.fixture(scope="module")
def sample():
    return parse(files.SAMPLE_TEXT)


# ---------- structured fields ----------

def test_personal_information(sample):
    _, r = sample
    assert r.personal.name.value == "Asha Rao"
    assert r.personal.email.value == "asha.rao@example.com"
    assert r.personal.phone.value == "+91 98765 43210"
    assert r.personal.linkedin.value == "linkedin.com/in/asha-rao"
    assert r.personal.github.value == "github.com/asharao"


def test_education(sample):
    _, r = sample
    btech, school = r.education
    assert (btech.degree, btech.field_of_study) == ("B.Tech", "Computer Science and Engineering")
    assert btech.institution == "RV College of Engineering"
    assert (btech.start_year, btech.end_year, btech.score) == ("2021", "2025", "CGPA: 8.6/10")
    assert (school.degree, school.institution, school.score) == ("Class XII", "Delhi Public School", "92%")
    assert school.field_of_study is None  # "(CBSE)" is a board, not a field


def test_experience(sample):
    _, r = sample
    [job] = r.experience
    assert (job.title, job.organization) == ("Software Development Intern", "Infosys")
    assert (job.start_date, job.end_date) == ("Jun 2024", "Aug 2024")
    assert len(job.description) == 2
    assert "Spring Boot" in job.skills and "PostgreSQL" in job.skills


def test_projects(sample):
    _, r = sample
    skillbridge, tracker = r.projects
    assert skillbridge.name == "SkillBridge"
    assert skillbridge.technologies == ["React", "FastAPI", "AWS"]
    assert skillbridge.links == ["github.com/asharao/skillbridge"]
    assert tracker.name == "Expense Tracker" and set(tracker.technologies) == {"Flask", "SQLite"}


def test_certifications(sample):
    _, r = sample
    aws, nptel = r.certifications
    assert (aws.name, aws.issuer, aws.year) == (
        "AWS Certified Cloud Practitioner", "Amazon Web Services", "2024")
    assert (nptel.issuer, nptel.year) == ("NPTEL", "2023")


def test_summary_and_sections(sample):
    _, r = sample
    assert r.summary.value.startswith("Final-year computer science student")
    assert r.sections_found[:3] == ["summary", "education", "skills"]


# ---------- skills ----------

def test_aliases_are_normalised_to_one_skill(sample):
    _, r = sample
    react = [s for s in r.skills.explicit if s.name == "React"]
    assert len(react) == 1
    assert set(react[0].matched_text) == {"ReactJS", "React.js"}


def test_explicit_skills_carry_evidence_from_the_text(sample):
    cleaned, r = sample
    names = {s.name for s in r.skills.explicit}
    assert {"Java", "C", "C++", "SQL", "Django", "Spring Boot", "Git", "Docker"} <= names
    for skill in r.skills.explicit:
        assert skill.evidence, skill.name
        assert all(e.text in cleaned for e in skill.evidence)


def test_inferred_skills_are_separate_and_not_accepted():
    _, r = parse("SKILLS\nDjango, Spring Boot, Flutter\n")
    explicit = {s.name for s in r.skills.explicit}
    inferred = {s.name: s for s in r.skills.inferred}
    assert explicit == {"Django", "Spring Boot", "Flutter"}
    assert {"Python", "Java", "Dart"} <= set(inferred)
    assert inferred["Python"].inferred_from == ["Django"]
    assert inferred["Python"].evidence[0].text == "Django, Spring Boot, Flutter"
    assert all(s.accepted is False for s in r.skills.inferred)
    assert not explicit & set(inferred)  # never both


def test_skill_written_in_resume_is_not_also_inferred():
    _, r = parse("SKILLS\nPython, Django\n")
    assert "Python" in {s.name for s in r.skills.explicit}
    assert "Python" not in {s.name for s in r.skills.inferred}


@pytest.mark.parametrize("text", [
    "ACHIEVEMENTS\nI want to go places and lead R&D teams.",
    "SUMMARY\nI got a C grade once and learned to swift-ly recover.",
    "SUMMARY\nI love to express ideas and spring into action.",
])
def test_ordinary_words_are_not_skills(text):
    _, r = parse(text)
    assert r.skills.explicit == []


def test_ambiguous_skills_are_found_inside_skills_section():
    _, r = parse("SKILLS\nGo, R, C, Swift\n")
    assert {s.name for s in r.skills.explicit} == {"Go", "R", "C", "Swift"}


def test_links_are_not_skills():
    _, r = parse("Asha Rao\ngithub.com/asha | docker.com/asha\n")
    assert r.skills.explicit == []


# ---------- nothing invented ----------

def test_missing_information_stays_empty():
    _, r = parse("SKILLS\nPython, SQL\n")
    assert r.personal.name is None and r.personal.email is None and r.personal.phone is None
    assert r.education == [] and r.experience == [] and r.projects == [] and r.certifications == []
    assert "The candidate's name could not be identified." in r.warnings
    assert "No 'Education' section heading was found." in r.warnings


def test_every_evidence_quote_is_in_the_text(sample):
    cleaned, r = sample
    quotes = list(all_evidence(r))
    assert len(quotes) > 20
    for evidence in quotes:
        assert evidence.text in cleaned, evidence.text


# ---------- extractors ----------

def test_pdf_text_is_extracted():
    result = extract_pdf(files.text_pdf())
    assert "Ravi Kumar" in result.text and "National Institute of Technology" in result.text
    assert result.page_count == 1


@pytest.mark.parametrize(("data", "code"), [
    (files.image_only_pdf(), FailureCode.UNSUPPORTED_NO_TEXT),
    (files.encrypted_pdf(), FailureCode.PASSWORD_PROTECTED),
    (files.corrupted_pdf(), FailureCode.CORRUPTED_FILE),
    (files.text_pdf(["Hi"]), FailureCode.UNSUPPORTED_NO_TEXT),  # almost empty
])
def test_pdf_failures_have_reason_codes(data, code):
    with pytest.raises(ExtractionFailure) as raised:
        extract_pdf(data)
    assert raised.value.code == code
    assert raised.value.message


def test_docx_text_includes_header_and_tables():
    data = files.sample_docx(
        "EDUCATION\nB.Tech in Computer Science, Some Engineering College, 2025",
        header="Meera Iyer | meera@example.com",
        table_rows=[["Languages", "Python, Java"], ["Tools", "Git, Docker"]],
    )
    text = extract_docx(data).text
    assert text.startswith("Meera Iyer | meera@example.com")
    assert "Python, Java" in text and "Git, Docker" in text


@pytest.mark.parametrize(("data", "code"), [
    (files.empty_docx(), FailureCode.UNSUPPORTED_NO_TEXT),
    (files.broken_docx(), FailureCode.CORRUPTED_FILE),
])
def test_docx_failures_have_reason_codes(data, code):
    with pytest.raises(ExtractionFailure) as raised:
        extract_docx(data)
    assert raised.value.code == code
