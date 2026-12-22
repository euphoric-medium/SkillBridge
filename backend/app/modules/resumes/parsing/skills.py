"""Find skills in resume sections and separate explicit from inferred ones."""

import re
from dataclasses import dataclass, field
from functools import lru_cache

from app.modules.resumes.parsing.schemas import Evidence, ExplicitSkill, InferredSkill, SkillsResult
from app.modules.resumes.parsing.sections import Section
from app.modules.resumes.parsing.skill_catalog import (
    AMBIGUOUS,
    CASED_ALIASES,
    INFERENCE_RULES,
    SAFE_ALIASES,
    SKILLS,
)
from app.modules.resumes.parsing.text import strip_bullet

MAX_EVIDENCE_PER_SKILL = 3


@dataclass(frozen=True)
class _Pattern:
    skill: str
    regex: re.Pattern
    skills_section_only: bool


@lru_cache
def _patterns() -> list[_Pattern]:
    patterns = []
    for skill, aliases in SKILLS.items():
        for alias in {*aliases, skill.lower()}:
            ambiguous = skill in AMBIGUOUS and alias not in SAFE_ALIASES
            spelled = CASED_ALIASES.get(alias, skill if alias == skill.lower() else alias)
            body = re.escape(spelled if ambiguous else alias)
            body = body.replace(r"\ ", r"\s+")  # "spring boot" also matches "Spring  Boot"
            regex = re.compile(
                rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9+#])",
                0 if ambiguous else re.IGNORECASE,
            )
            patterns.append(_Pattern(skill, regex, ambiguous))
    # Longest first, so "React Native" wins over "React" and "Spring Boot" over "Spring".
    return sorted(patterns, key=lambda p: len(p.regex.pattern), reverse=True)


@dataclass
class SkillMention:
    skill: str
    matched_text: str
    section: str
    line: str


_LINK = re.compile(r"\S+@\S+|(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|in|io|dev|me|org|net|app)/\S*", re.I)


def _mask_links(text: str) -> str:
    # "github.com/asha" is a link, not the skill GitHub. Same length keeps positions.
    return _LINK.sub(lambda m: " " * len(m.group(0)), text)


def find_skills_in_line(line: str, section: str) -> list[SkillMention]:
    text = _mask_links(strip_bullet(line))
    taken: list[tuple[int, int]] = []
    mentions = []
    for pattern in _patterns():
        if pattern.skills_section_only and section != "skills":
            continue
        for match in pattern.regex.finditer(text):
            start, end = match.span()
            if any(start < t_end and end > t_start for t_start, t_end in taken):
                continue  # part of a longer skill already found here
            taken.append((start, end))
            mentions.append(SkillMention(pattern.skill, match.group(0), section, line))
    return mentions


def find_skill_names(lines: list[str], section: str) -> list[str]:
    """Canonical skill names mentioned in some lines, in first-seen order."""
    names: list[str] = []
    for line in lines:
        for mention in find_skills_in_line(line, section):
            if mention.skill not in names:
                names.append(mention.skill)
    return names


@dataclass
class _Collected:
    matched: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)


def extract_skills(sections: list[Section]) -> SkillsResult:
    collected: dict[str, _Collected] = {}
    for section in sections:
        for line in section.lines:
            for mention in find_skills_in_line(line, section.key):
                entry = collected.setdefault(mention.skill, _Collected())
                if mention.matched_text not in entry.matched:
                    entry.matched.append(mention.matched_text)
                evidence = Evidence(section=section.key, text=line)
                if evidence not in entry.evidence and len(entry.evidence) < MAX_EVIDENCE_PER_SKILL:
                    entry.evidence.append(evidence)

    explicit = [
        ExplicitSkill(name=name, matched_text=found.matched, evidence=found.evidence)
        for name, found in collected.items()
    ]

    inferred = []
    for target, triggers, reason in INFERENCE_RULES:
        if target in collected or any(s.name == target for s in inferred):
            continue  # already explicit (or already suggested): nothing to infer
        present = [skill for skill in triggers if skill in collected]
        if not present:
            continue
        present.sort(key=list(collected).index)
        evidence = []
        for skill in present:
            for item in collected[skill].evidence:
                if item not in evidence and len(evidence) < MAX_EVIDENCE_PER_SKILL:
                    evidence.append(item)
        inferred.append(
            InferredSkill(name=target, inferred_from=present, reason=reason, evidence=evidence)
        )
    return SkillsResult(explicit=explicit, inferred=inferred)
