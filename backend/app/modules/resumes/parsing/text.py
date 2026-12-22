"""Clean raw extracted text into tidy lines.

The cleaned text is what gets stored and what all evidence quotes come from,
so every quote can be found in the stored text exactly.
"""

import re
import unicodedata

BULLET = "• "
# Common bullet characters at the start of a line (including PDF private-use glyphs).
_BULLET_PATTERN = re.compile(r"^\s*(?:[•●○◦▪▫■□►▶➢➤✓✔∙·\-–—*]|\uf0b7|\uf0a7|\uf076|\uf0d8)\s+")
_SPACES = re.compile(r"[ \t\u00a0\u2000-\u200b]+")


def clean_text(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw).replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for line in text.split("\n"):
        line = "".join(ch for ch in line if ch == "\t" or unicodedata.category(ch)[0] != "C")
        if _BULLET_PATTERN.match(line):
            line = BULLET + _BULLET_PATTERN.sub("", line, count=1)
        line = _SPACES.sub(" ", line).strip()
        if line == BULLET.strip():
            continue
        lines.append(line)
    # Collapse runs of blank lines to one.
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return cleaned.strip()


def is_bullet(line: str) -> bool:
    return line.startswith(BULLET)


def strip_bullet(line: str) -> str:
    return line[len(BULLET):] if is_bullet(line) else line
