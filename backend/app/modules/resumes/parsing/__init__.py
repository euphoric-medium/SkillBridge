"""Deterministic resume parsing: file bytes -> plain text -> structured data.

Stages (each one replaceable on its own, e.g. by an AI-based version later):
  extractors.py  PDF/DOCX bytes -> plain text          (PyMuPDF, python-docx)
  text.py        clean the text into lines             (bullets, spacing)
  sections.py    find headings like "Education"        (dictionary of headings)
  skills.py      find skills, explicit vs inferred     (skill_catalog.py)
  fields.py      contact, education, experience, ...   (regular expressions)
  pipeline.py    runs text.py -> sections -> fields/skills
No LLM or external service is used.
"""
