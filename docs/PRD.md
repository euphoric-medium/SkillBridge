# SkillBridge product requirements

Draft 0.3, last updated 23 December 2026.

This is the requirements document for the SkillBridge MVP. It was written before any code, and the architecture, data model, API, evaluation and interface were all built from it. Requirement IDs such as FR-EXT-03 or NFR-SEC-05 are referenced throughout the code, so they never change meaning and retired IDs are never reused.

Some values the document leaves open (marked TBD) have since been settled in the code, for example the upload size limit and the token lifetime. Where the two disagree, the code and its tests describe what SkillBridge actually does today.

### Revision History

| Version | Date | Summary |
|---|---|---|
| 0.1 | 2026-12-22 | Initial draft. |
| 0.2 | 2026-12-22 | Priorities reassessed into Essential / Deferrable / Future for a 17-day MVP window. Resume versioning finalized. Multiple-resume matching behaviour clarified. Evaluation plan scaled to a two-person team. Seven open decisions resolved by the product owner and seven resolved by scope review (pending confirmation). Duplicate requirements merged. Every requirement now maps to an acceptance criterion. |
| 0.3 | 2026-12-23 | The project has one developer, not two; the team size and evaluation workload are corrected. Introductory sections rewritten. No requirement changed. |

---

## Table of Contents

1. [Purpose and Scope](#1-purpose-and-scope)
2. [Product Overview](#2-product-overview)
3. [Key Concepts and Glossary](#3-key-concepts-and-glossary)
4. [Finalized Product Decisions](#4-finalized-product-decisions)
5. [Target Users](#5-target-users)
6. [MVP Functional Requirements](#6-mvp-functional-requirements)
7. [User Journeys](#7-user-journeys)
8. [Non-functional Requirements](#8-non-functional-requirements)
9. [AI Quality and Evaluation Plan](#9-ai-quality-and-evaluation-plan)
10. [MVP Exclusions](#10-mvp-exclusions)
11. [Success Metrics](#11-success-metrics)
12. [Acceptance Criteria](#12-acceptance-criteria)
13. [Decisions Register](#13-decisions-register)
14. [Assumptions, Dependencies and Risks](#14-assumptions-dependencies-and-risks)
15. [Appendix A — Module Traceability](#appendix-a--module-traceability)
16. [Appendix B — Retired Requirement IDs](#appendix-b--retired-requirement-ids)

---

## 1. Purpose and Scope

### 1.1 Purpose

This document says what the SkillBridge MVP has to do, and the rest of the project is built against it. It doesn't describe how anything is implemented.

### 1.2 Scope

It starts with what the product is and the decisions already made about it, then sets out the functional requirements by delivery tier, the main user journeys and the non-functional requirements. After that come the plan for evaluating the matching engine, what the MVP deliberately leaves out, the success metrics and acceptance criteria, and the register of decisions, both settled and still open.

### 1.3 Delivery context

SkillBridge is a student project built by one developer, with a 17-day window for the MVP. The priorities in this document are set so that a working, credible MVP fits in that time.

### 1.4 Conventions

**Priority tiers**

| Tier | Meaning |
|---|---|
| **Essential** | Required for MVP acceptance. Built within the 17-day window. All security, authentication, authorization, data-integrity and core resume-privacy requirements are Essential. |
| **Deferrable** | Important but not required for MVP acceptance. Built only after every Essential requirement passes its acceptance criteria. If not built, it moves to the first post-MVP iteration. |
| **Future** | Post-MVP enhancement, recorded for traceability. It shall **not** be built in the MVP window. |
| **Retired** | The ID is kept for traceability but its content has been merged into another requirement. Retired IDs are never reused (Appendix B). |

**Other markers**

| Marker | Meaning |
|---|---|
| **TBD** | A value (threshold, limit, target) that must be decided or measured before implementation or release. All TBD values are listed in [Section 13.5](#135-values-to-set-before-implementation). |
| **OPEN DECISION** | A product decision not yet made. Indexed in [Section 13](#13-decisions-register) as `OD-xx`. |
| **Proposed** | A value suggested by this document. It is not an established fact and must be confirmed. |
| **Release gate** | A requirement that must be met before public launch but does not block development. |
| "shall" | A mandatory requirement. |
| "should" | A recommended behaviour. |

**Identifier prefixes**

| Prefix | Area |
|---|---|
| `D-` | Finalized product decision |
| `FR-` | Functional requirement |
| `NFR-` | Non-functional requirement |
| `EV-` | AI evaluation requirement |
| `AC-` | Acceptance criterion |
| `M-` | Success metric |
| `OD-` | Open or resolved decision |

Every requirement table has a **Verified by** column linking to its acceptance criteria in [Section 12](#12-acceptance-criteria). Future requirements have no acceptance criteria.

---

## 2. Product Overview

### 2.1 Product Summary

SkillBridge is an AI-powered resume-to-job semantic matching platform. It is aimed mainly at university students, fresh graduates and entry-level technical job seekers in India.

Candidates upload a resume. SkillBridge extracts a structured profile from it covering skills, experience, projects and education. The candidate reviews and corrects that profile. SkillBridge then ranks technical job listings by how relevant they are to the candidate. It does this by comparing the meaning of the candidate's profile with the meaning of each job description, and by comparing skills, rather than relying only on keyword overlap.

### 2.2 Problem Statement

Entry-level technical candidates often have limited formal work experience. Their relevant capability is often shown through projects, coursework, internships and skills, and it may be described in different words from those used in job descriptions. Keyword-only matching can miss relevant jobs, or rank them poorly, when the wording differs even though the meaning matches. Candidates also get little feedback on why a job fits them or which skills they lack.

### 2.3 Product Goals (MVP)

| ID | Goal |
|---|---|
| G-01 | Turn an uploaded resume into a structured profile that the candidate can review and correct. |
| G-02 | Recommend relevant Indian entry-level technical jobs, ranked by a combination of semantic and skill-based relevance. |
| G-03 | Explain every recommendation with evidence that can be traced back to the resume and the job description. |
| G-04 | Show candidates which required and preferred skills they have and which they lack. |
| G-05 | Let candidates browse, search, filter and save jobs, and revisit past matching results. |
| G-06 | Build a job catalogue from external job APIs that is normalized, validated and deduplicated. |

### 2.4 Product Principles

1. **Candidate-first.** Every MVP feature serves the job seeker. No recruiter-facing functionality is in scope.
2. **Evidence over assertion.** Match explanations cite resume and job content. Inferred information is always labelled as inferred.
3. **Honest scoring.** Match scores measure relevance. They are never presented as the probability of being hired or shortlisted. No performance claim is made before it has been measured.
4. **Candidate control.** The candidate corrects extracted data, chooses which resume is used for matching, and can delete their data.
5. **Reproducibility.** Every matching result can be traced to the exact Resume Version (original file + Profile Revision) and to the Algorithm and Model Versions that produced it.

---

## 3. Key Concepts and Glossary

| Term | Definition |
|---|---|
| **Candidate** | A registered user of SkillBridge looking for technical jobs. |
| **Account Profile** | Candidate-level information not tied to a particular resume: display name and registered email. |
| **Resume** | A PDF or DOCX file uploaded by a candidate, with a candidate-assigned name. |
| **Original Resume File** | The exact bytes uploaded, identified by a file ID and a content hash. It is immutable and is never modified by extraction or profile editing. |
| **Structured Profile** | The structured data for one resume: skills, education, experience, projects and certifications. Each resume has its own Structured Profile (D-29). |
| **Profile Revision** | An immutable snapshot of a resume's Structured Profile. The first revision is the raw extraction output. Each saved candidate edit creates a new revision. |
| **Resume Version** | **The pair (Original Resume File, Profile Revision).** Every Matching Run references both parts (D-28). |
| **Confirmed Profile Revision** | A Profile Revision that the candidate has explicitly confirmed as accurate. |
| **Provisional Result** | A Match Result generated from a Profile Revision that was unconfirmed when the run executed. |
| **Default Resume** | The resume whose extraction automatically triggers matching, and which is shown first in recommendations. Only a successfully processed resume can be the Default Resume. |
| **Skill evidence types** | Every skill in a Profile Revision has exactly one of these types: |
| &nbsp;&nbsp;• Explicit | Directly stated in the resume text, with a reference to the source text or section. |
| &nbsp;&nbsp;• Inferred | Derived by the system without a direct statement, and not yet accepted by the candidate. Excluded from match scoring (D-33). |
| &nbsp;&nbsp;• Inferred – Accepted | An Inferred skill the candidate has accepted. It is used in scoring, and is still displayed as inferred in origin (D-24). |
| &nbsp;&nbsp;• Candidate-added | Added manually by the candidate during review. It has no resume source reference. |
| **Job Listing** | A normalized job record in the SkillBridge catalogue. |
| **Job Source** | The external API provider (or sample dataset) a listing came from. |
| **Source Terms Record** | Per-source configuration recording the outcome of the provider evaluation: storage permission, embedding permission, attribution requirement, rate limits and retention obligations. |
| **Matching Run** | One execution of the matching engine for one Resume Version against the active job catalogue. It produces a ranked list of Match Results. |
| **Match Result** | One job's ranking position, numerical score, qualitative category, explanation and skill-gap analysis within a Matching Run. |
| **Algorithm Version** | An identifier for the matching logic and configuration (weights, thresholds, scoring formula, explanation templates). |
| **Model Version** | An identifier for the AI models used (embedding model and extraction model/method). |
| **Saved Job** | A job listing the candidate has bookmarked. |

---

## 4. Finalized Product Decisions

These decisions are fixed for the MVP. They are requirements, not suggestions.

### 4.1 Product Direction

| ID | Decision |
|---|---|
| D-01 | SkillBridge is a candidate-focused platform. |
| D-02 | The launch market is India only. |
| D-03 | Only technical jobs are supported. |
| D-04 | Target audience: students, fresh graduates and entry-level candidates. |

### 4.2 Supported Job Categories and Opportunity Types

| ID | Category |
|---|---|
| D-05.1 | Software development |
| D-05.2 | Backend development |
| D-05.3 | Frontend development |
| D-05.4 | Data analytics and engineering |
| D-05.5 | Artificial intelligence and machine learning |
| D-05.6 | Cloud and DevOps |
| D-05.7 | Cybersecurity |

| ID | Decision |
|---|---|
| D-06 | Supported opportunity types: internships, graduate opportunities and entry-level positions. |

### 4.3 Resume, Matching and Data Decisions

| ID | Decision |
|---|---|
| D-07 | Resumes are accepted in PDF and DOCX formats. |
| D-08 | AI extracts structured information and generates a candidate profile. |
| D-09 | Candidates can review, correct and edit extracted information. |
| D-10 | Matching may begin automatically after extraction, but results stay provisional until the candidate confirms the profile. |
| D-11 | The original uploaded resume shall remain unchanged when the extracted profile is edited. |
| D-12 | Candidates can upload multiple resumes, and can name, select, set as default and delete them. |
| D-13 | Every matching run shall reference the exact resume version used. |
| D-14 | Job discovery offers AI-powered personalized recommendations and manual catalogue browsing, with search and filters for role, company, location, experience level and employment type. |
| D-15 | External job APIs are the primary source of job listings. |
| D-16 | SkillBridge maintains its own PostgreSQL job catalogue. |
| D-17 | Job ingestion shall normalize, validate and deduplicate incoming listings. |
| D-18 | Job descriptions and embeddings are stored internally only where the API provider's terms permit it. |
| D-19 | The external job API provider is **not yet selected**. Selection is a prerequisite for production integration (OD-02). |
| D-20 | A small set of sample listings may be used for development and testing. Manual job creation is not the primary production strategy. |
| D-21 | Matching combines semantic similarity based on text embeddings with skill-based matching, and considers both required and preferred skills. |
| D-22 | Each match displays a numerical score and a qualitative category. |
| D-23 | Scores shall eventually be calibrated and evaluated, and shall never be presented as hiring probabilities. |
| D-24 | Explicitly supported skills shall be clearly distinguished from inferred skills. |
| D-25 | Candidates can bookmark jobs, view and remove saved jobs, and open external application links. |
| D-26 | No application status tracking and no automatic applications. |
| D-27 | Candidates can revisit previous matching runs. Historical results retain the resume version and the algorithm/model version used. |

### 4.4 Decisions Resolved in Version 0.2 (Product Owner)

| ID | Decision | Source |
|---|---|---|
| D-28 | A Resume Version consists of the immutable Original Resume File **and** a specific immutable Profile Revision. Every Matching Run references both. | OD-01 |
| D-29 | Each resume has its own separate Structured Profile. There is no merged candidate-wide profile. | OD-06 |
| D-30 | When deleting the Default Resume, the candidate must select another default (where another successfully processed resume exists). | OD-07 |
| D-31 | OCR is deferred. Scanned or image-only PDFs receive a clear unsupported-file message. | OD-11 |
| D-32 | Remote opportunities explicitly available to candidates in India are included in scope. | OD-15 |
| D-33 | Unaccepted inferred skills are excluded from match scores. | OD-20 |
| D-34 | MVP explanations are deterministic and template-based, grounded in stored evidence. | OD-25 |
| D-35 | Matching runs automatically after successful extraction only for the first/Default Resume. Additional resumes are extracted automatically, but the candidate initiates their matching. The candidate can explicitly select any successfully processed resume for matching. | v0.2 review |

---

## 5. Target Users

The personas below are derived only from the target audience defined in D-04. User research has not yet been carried out to validate them.

| Persona | Description | Primary need |
|---|---|---|
| **University student** | Currently enrolled, often looking for internships. Experience comes mainly from projects, coursework and hackathons. | Find internships that fit current skills; understand which skills to build. |
| **Fresh graduate** | Recently graduated, looking for a first full-time role or graduate programme. | Find entry-level and graduate roles that match their academic and project background. |
| **Entry-level candidate** | Has limited professional experience (for example, one internship or a short first job) and is looking for an entry-level technical role. | Find roles where their practical experience is relevant despite differences in wording. |

---

## 6. MVP Functional Requirements

### 6.0 Delivery Tier Summary

All 14 MVP modules from the product brief remain in scope. Deferral applies only to secondary capabilities within modules.

| Module | Essential | Deferrable | Future |
|---|---|---|---|
| 6.1 Registration and login | 7 | 1 | 2 |
| 6.2 Candidate profile management | 4 | 1 | 1 |
| 6.3 Resume upload and management | 14 | 2 | — |
| 6.4 Resume parsing and extraction | 10 | 2 | 1 |
| 6.5 Profile review and correction | 9 | 1 | — |
| 6.6 External job API ingestion | 14 | 2 | 1 |
| 6.7 Internal job catalogue | 6 | 1 | — |
| 6.8 Browsing, searching, filtering | 10 | 2 | — |
| 6.9 Semantic and skill-based matching | 13 | 1 | 1 |
| 6.10 Ranked recommendations | 7 | 2 | — |
| 6.11 Explainable results | 6 | 1 | 1 |
| 6.12 Skill gap analysis | 4 | 1 | — |
| 6.13 Saved jobs | 7 | — | — |
| 6.14 Match history | 3 | 2 | 1 |

**Deferred in v0.2 (Deferrable):** FR-AUTH-09 (password reset), FR-PROF-04, FR-RES-09, FR-RES-16, FR-EXT-09, FR-EXT-10, FR-REV-11, FR-ING-16 (scheduled ingestion), FR-ING-17 (cross-source deduplication), FR-CAT-07, FR-BRW-09, FR-BRW-12, FR-MAT-12, FR-REC-07, FR-REC-08, FR-EXP-04, FR-GAP-03, FR-HIS-04, FR-HIS-05.

**Future (not built in MVP):** FR-AUTH-08 (email verification), FR-AUTH-10 (social sign-in), FR-PROF-06 (email change), FR-EXT-13 (OCR), FR-ING-18 (operator web UI), FR-MAT-15 (automatic re-matching), FR-EXP-08 (generative explanations), FR-HIS-06.

### 6.1 User Registration and Login (`FR-AUTH`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-AUTH-01 | The system shall allow a new user to register with an email address, password and display name. Email and password is the only sign-in method in the MVP. | Essential | AC-AUTH-01 |
| FR-AUTH-02 | The system shall reject registration if the email address is already registered, without creating a second account. | Essential | AC-AUTH-02 |
| FR-AUTH-03 | The system shall enforce a password policy that follows current NIST SP 800-63B guidance (exact minimum length and rules TBD; Section 13.5). Rejections shall state which rule was not met. | Essential | AC-AUTH-08 |
| FR-AUTH-04 | The system shall allow a registered user to log in with email and password and receive an authenticated session or token. | Essential | AC-AUTH-01 |
| FR-AUTH-05 | The system shall allow an authenticated user to log out, invalidating the session or token on the client and, where the mechanism supports it, on the server. | Essential | AC-AUTH-06 |
| FR-AUTH-06 | The system shall return the same generic error for every failed login. It shall not reveal whether the email or the password was wrong. | Essential | AC-AUTH-03 |
| FR-AUTH-07 | The system shall require authentication for every candidate-specific page and API endpoint (resumes, profiles, matches, saved jobs, history). | Essential | AC-AUTH-04 |
| FR-AUTH-08 | Email address verification before full access. | Future | — |
| FR-AUTH-09 | The system should provide a password-reset flow using a time-limited, single-use token sent to the registered email address. Requires an email-sending service. | Deferrable | AC-AUTH-10 |
| FR-AUTH-10 | Social or single sign-on login (for example Google). | Future | — |

### 6.2 Candidate Profile Management (`FR-PROF`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-PROF-01 | The system shall maintain an Account Profile for each candidate containing a display name and the registered email address. | Essential | AC-PROF-01 |
| FR-PROF-02 | The candidate shall be able to view the Account Profile and edit the display name. The registered email is read-only in the MVP. | Essential | AC-PROF-01 |
| FR-PROF-03 | The system shall maintain a separate Structured Profile for each resume, independent of the Account Profile and of the candidate's other resumes (D-29). | Essential | AC-PROF-02 |
| FR-PROF-04 | The Account Profile area should show which resume is the Default Resume and whether its latest Profile Revision is confirmed. | Deferrable | AC-PROF-03 |
| FR-PROF-05 | The candidate shall be able to delete their account and all associated data after an explicit confirmation step (scope in NFR-RET-02). | Essential | AC-NFR-03 |
| FR-PROF-06 | Changing the registered email address, with re-verification. | Future | — |

### 6.3 Resume Upload and Management (`FR-RES`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-RES-01 | The candidate shall be able to upload a resume in PDF or DOCX format. | Essential | AC-RES-01 |
| FR-RES-02 | The system shall reject files that are not valid PDF or DOCX documents, using the validation defined in NFR-FILE-01, and return a clear error message. | Essential | AC-RES-02 |
| FR-RES-03 | The system shall reject files above the maximum size (NFR-FILE-02) and return a clear error message. Nothing is stored for a rejected file. | Essential | AC-RES-03 |
| FR-RES-04 | The candidate shall be able to name a resume at upload time. If no name is given, the uploaded file name is used. | Essential | AC-RES-11 |
| FR-RES-05 | The candidate shall be able to rename a resume. | Essential | AC-RES-05 |
| FR-RES-06 | The candidate shall be able to view a list of their resumes, showing name, upload date, processing status, confirmation status of the latest Profile Revision, and whether it is the Default Resume. | Essential | AC-RES-01 |
| FR-RES-07 | The system shall store the Original Resume File unchanged. No later operation (extraction, profile editing, re-extraction) shall modify it. | Essential | AC-RES-07 |
| FR-RES-08 | The system shall record a content hash (for example SHA-256) of each Original Resume File at upload. | Essential | AC-RES-07 |
| FR-RES-09 | The candidate should be able to download their own Original Resume File. | Deferrable | AC-RES-13 |
| FR-RES-10 | Only a successfully processed resume (status `extracted`) can be the Default Resume. While the candidate has at least one successfully processed resume, exactly one of them shall be the Default Resume. The candidate shall be able to set any successfully processed resume as the Default Resume. | Essential | AC-RES-05, AC-RES-06 |
| FR-RES-11 | When a resume's extraction succeeds and the candidate has no Default Resume, that resume shall automatically become the Default Resume. This covers the first resume and the case where the previous default was deleted with no replacement available. If several resumes are processing at once, the first to succeed becomes the default. | Essential | AC-RES-04, AC-RES-09 |
| FR-RES-12 | The candidate shall be able to select any of their successfully processed resumes for a matching run, not only the Default Resume (D-35). | Essential | AC-MAT-03 |
| FR-RES-13 | The candidate shall be able to delete a resume after an explicit confirmation step. | Essential | AC-RES-05 |
| FR-RES-14 | When the candidate deletes the Default Resume and at least one other successfully processed resume exists, the deletion flow shall require the candidate to select a new Default Resume before the deletion completes (D-30). If no other successfully processed resume exists, the deletion proceeds and FR-RES-11 applies to the next successful extraction. | Essential | AC-RES-09 |
| FR-RES-15 | Deleting a resume shall remove the Original Resume File, its Profile Revisions and its profile embeddings from active storage. Match runs that reference it are handled as defined in **OD-08 (open; blocks implementation)**. | Essential | AC-RES-10 |
| FR-RES-16 | The system should enforce a maximum number of resumes per candidate (value: OD-09). | Deferrable | AC-RES-14 |

### 6.4 Resume Parsing and Structured Extraction (`FR-EXT`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-EXT-01 | After every successful upload (first or additional resume), the system shall automatically extract text from the file without further action from the candidate. | Essential | AC-EXT-01, AC-EXT-08 |
| FR-EXT-02 | Extraction shall run asynchronously. The upload request shall return before extraction finishes. | Essential | AC-EXT-01 |
| FR-EXT-03 | The system shall expose a processing status for each resume with the states `uploaded`, `processing`, `extracted` and `failed`. A `failed` resume shall carry a machine-readable reason code and a human-readable message. | Essential | AC-EXT-01 |
| FR-EXT-04 | The system shall extract, where present: skills; education (institution, degree, field, dates); experience and internships (organization, title, dates, description); projects (title, description, technologies); and certifications. *(Final schema to be fixed in the data-model document.)* | Essential | AC-EXT-02 |
| FR-EXT-05 | Each extracted skill shall be recorded as **Explicit** (with a reference to the source text or section) or **Inferred** (with the source context it was derived from). | Essential | AC-EXT-03 |
| FR-EXT-06 | The system shall normalize skill names to canonical forms using a skill taxonomy (for example, "ReactJS" and "React.js" both become "React"). *(Taxonomy source: OD-10, open.)* | Essential | AC-EXT-06 |
| FR-EXT-07 | The extraction output shall be stored as the first Profile Revision, recording the extraction model/method version. | Essential | AC-EXT-05 |
| FR-EXT-08 | If a file yields no usable text (for example, a scanned or image-only PDF), the system shall mark it `failed` with reason `unsupported_no_text`. The message shall explain that scanned or image-only files are not supported and ask for a text-based PDF or DOCX (D-31). | Essential | AC-EXT-04 |
| FR-EXT-09 | Transient extraction failures should be retried automatically up to a configured limit (TBD) before the resume is marked `failed`. | Deferrable | AC-EXT-11 |
| FR-EXT-10 | The candidate should be able to retry extraction for a `failed` resume. Until this exists, the candidate re-uploads the file. | Deferrable | AC-EXT-12 |
| FR-EXT-11 | Extraction shall not invent information. Every extracted field except Inferred skills shall be traceable to the resume text. | Essential | AC-EXT-07 |
| FR-EXT-12 | If extraction uses an external AI service, only the resume content needed for extraction shall be sent. No account credentials or other account data shall be sent. *(Extraction method and provider: OD-12, open. Disclosure: NFR-PRIV-05.)* | Essential | AC-EXT-10 |
| FR-EXT-13 | OCR support for scanned or image-only resumes. | Future | — |

### 6.5 Candidate Profile Review and Correction (`FR-REV`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-REV-01 | After extraction, the system shall present the Structured Profile to the candidate for review. | Essential | AC-REV-08 |
| FR-REV-02 | The review screen shall show each skill's evidence type (Explicit, Inferred, Inferred – Accepted, Candidate-added) using text or icons, not colour alone. | Essential | AC-REV-01 |
| FR-REV-03 | The candidate shall be able to add, edit and remove skills, education entries, experience entries, projects and certifications. Added skills are recorded as Candidate-added. | Essential | AC-REV-02 |
| FR-REV-04 | The candidate shall be able to accept an Inferred skill (it becomes Inferred – Accepted) or reject it (it is removed from the profile). Unaccepted and rejected inferred skills shall not contribute to match scores (D-33). | Essential | AC-REV-03, AC-REV-07 |
| FR-REV-05 | Saving edits shall create a new immutable Profile Revision. Earlier revisions shall be kept while any Matching Run references them, subject to the deletion rules (FR-RES-15, NFR-RET-02). | Essential | AC-REV-02 |
| FR-REV-06 | *Retired; merged into FR-RES-07.* | Retired | — |
| FR-REV-07 | The candidate shall be able to explicitly confirm a Profile Revision. The confirmation timestamp shall be recorded. | Essential | AC-REV-04 |
| FR-REV-08 | The confirmation state (`unconfirmed` / `confirmed`) of the Profile Revision used shall be shown wherever its match results appear. | Essential | AC-REV-04, AC-MAT-14 |
| FR-REV-09 | Saving edits to a confirmed Profile Revision shall create a new, unconfirmed revision that needs confirmation again. | Essential | AC-REV-05 |
| FR-REV-10 | Edited fields shall be validated before saving (for example, required fields not empty and end date not before start date), with field-level error messages. | Essential | AC-REV-06 |
| FR-REV-11 | The review screen should display the relevant original resume text alongside extracted fields. | Deferrable | AC-REV-09 |

### 6.6 External Job API Ingestion (`FR-ING`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-ING-01 | Ingestion shall use a provider-independent adapter interface. The sample dataset and every external provider shall be implemented as adapters, so that sources can be added or replaced without changing the catalogue, matching or browsing modules. | Essential | AC-ING-14 |
| FR-ING-02 | **Production prerequisite:** No external provider shall be integrated for production until the evaluation in OD-02 is complete and recorded as a complete Source Terms Record. Ingestion shall refuse to run a production source whose Source Terms Record is incomplete. Until a provider is selected, development and testing use the sample dataset (FR-ING-12). | Essential | AC-ING-15, AC-REL-02 |
| FR-ING-03 | Ingestion shall be runnable on demand through an operator command-line command. It shall not be exposed through any candidate-accessible interface. | Essential | AC-ING-11 |
| FR-ING-04 | Ingestion shall **normalize** listings to the internal schema: title, company, location(s), remote flag, employment type, experience level, category (D-05), description, required skills, preferred skills, posting date, expiry/closing date (if available), application URL, source and external identifier. | Essential | AC-ING-01 |
| FR-ING-05 | Ingestion shall **validate** each listing. Listings missing a mandatory field (title, company, description, application URL, source, external identifier) shall be rejected and logged with the reason. | Essential | AC-ING-02 |
| FR-ING-06 | Ingestion shall **deduplicate** listings within a source by `(source, external_id)`: re-ingesting a listing updates the existing record instead of creating a new one. *(Cross-source deduplication: FR-ING-17.)* | Essential | AC-ING-03 |
| FR-ING-07 | Ingestion shall keep only listings within scope: located in India, **or** remote and explicitly open to candidates in India (D-32); technical; in a supported category (D-05); and of a supported opportunity type (D-06). Remote roles not explicitly open to candidates in India shall be excluded. The classification method for category, experience level and remote eligibility shall be documented. | Essential | AC-ING-05 |
| FR-ING-08 | For each listing, ingestion shall store the source name, external identifier, original application URL, first-ingested timestamp, last-refreshed timestamp, the source's posting date, and the expiry date if provided. | Essential | AC-ING-06 |
| FR-ING-09 | Job descriptions shall be stored, and job embeddings computed and stored, only where the source's Source Terms Record permits it (D-18). | Essential | AC-ING-09 |
| FR-ING-10 | Ingestion shall extract required and preferred skills from each job and normalize them to the same skill taxonomy used for resumes (OD-10). Required and preferred skills shall be stored separately. *(Jobs that do not distinguish required from preferred skills: OD-33, open.)* | Essential | AC-ING-13 |
| FR-ING-11 | Ingestion shall mark a listing inactive when the source reports it closed or expired, or when it exceeds the listing age threshold (value: OD-13). Inactive listings shall not appear in browsing or in new Matching Runs. | Essential | AC-ING-07 |
| FR-ING-12 | The system shall support loading a small sample dataset through the same adapter, normalization and validation pipeline. Sample listings shall be flagged as sample data and excluded when production mode is configured. | Essential | AC-ING-10 |
| FR-ING-13 | *Retired; merged into NFR-API-01.* | Retired | — |
| FR-ING-14 | Each ingestion run shall record a run log: start/end time, source, and counts of listings fetched, accepted, rejected (by reason), updated and deactivated. | Essential | AC-ING-12 |
| FR-ING-15 | Source attribution shall be displayed on job listings wherever the Source Terms Record requires it. | Essential | AC-BRW-06 |
| FR-ING-16 | Ingestion should run automatically on a schedule (frequency: OD-13). | Deferrable | AC-ING-17 |
| FR-ING-17 | Ingestion should deduplicate listings across sources using a defined similarity rule (OD-14). Only needed once a second source is integrated. | Deferrable | AC-ING-04 |
| FR-ING-18 | An operator web interface for ingestion monitoring and triggers. | Future | — |

### 6.7 Internal Job Catalogue (`FR-CAT`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-CAT-01 | The system shall maintain a PostgreSQL job catalogue as the single internal source of listings for browsing and matching (D-16). | Essential | AC-BRW-01, AC-NFR-11 |
| FR-CAT-02 | Each listing shall have a stable internal identifier that does not change when the listing is re-ingested. | Essential | AC-CAT-01 |
| FR-CAT-03 | The catalogue shall enforce uniqueness on `(source, external_id)` at the database level. | Essential | AC-CAT-02 |
| FR-CAT-04 | Category, employment type, experience level, location, remote flag and active status shall be stored as filterable fields. | Essential | AC-BRW-03 |
| FR-CAT-05 | Each listing embedding shall record the embedding Model Version that produced it, so that stale embeddings can be detected and recomputed. | Essential | AC-CAT-03 |
| FR-CAT-06 | Listings referenced by saved jobs or match history shall not be hard-deleted while those references exist. They are marked inactive instead (subject to OD-16). | Essential | AC-CAT-04 |
| FR-CAT-07 | The catalogue should record when each listing's content last changed. | Deferrable | AC-CAT-06 |

### 6.8 Job Browsing, Searching and Filtering (`FR-BRW`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-BRW-01 | The candidate shall be able to browse active listings with pagination. | Essential | AC-BRW-01 |
| FR-BRW-02 | The candidate shall be able to search by keyword across job title, company and description. | Essential | AC-BRW-02 |
| FR-BRW-03 | The candidate shall be able to filter by **role/category** (D-05). | Essential | AC-BRW-03 |
| FR-BRW-04 | The candidate shall be able to filter by **company**. | Essential | AC-BRW-03 |
| FR-BRW-05 | The candidate shall be able to filter by **location** (Indian cities/states, and "Remote (India-eligible)" as a distinct option). | Essential | AC-BRW-03 |
| FR-BRW-06 | The candidate shall be able to filter by **experience level** (values: OD-17). | Essential | AC-BRW-03 |
| FR-BRW-07 | The candidate shall be able to filter by **employment type** (at least internship and full-time; further values: OD-17). | Essential | AC-BRW-03 |
| FR-BRW-08 | Filters shall be combinable with each other and with keyword search (logical AND). | Essential | AC-BRW-04 |
| FR-BRW-09 | The candidate should be able to sort results by posting date, newest first. | Deferrable | AC-BRW-07 |
| FR-BRW-10 | The candidate shall be able to open a job detail page showing the normalized details, source attribution (FR-ING-15) and the external application link. | Essential | AC-BRW-06 |
| FR-BRW-11 | A query with no results shall show an empty state that suggests relaxing filters. | Essential | AC-BRW-05 |
| FR-BRW-12 | The job detail page should show the candidate's match score and explanation when a Match Result exists for the selected resume (OD-18). | Deferrable | AC-BRW-08 |

### 6.9 Semantic and Skill-based Matching (`FR-MAT`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-MAT-01 | The system shall generate text embeddings for each Profile Revision used in matching and for each eligible listing, using one configured, versioned embedding model (OD-19, open). | Essential | AC-MAT-04, AC-CAT-03 |
| FR-MAT-02 | The system shall compute a **semantic similarity** component between the Profile Revision and each eligible listing. | Essential | AC-MAT-12 |
| FR-MAT-03 | The system shall compute a **skill-based** component that compares candidate skills against the job's required skills and preferred skills separately, with required skills weighted more heavily than preferred skills (weights TBD, set in configuration). | Essential | AC-MAT-12 |
| FR-MAT-04 | The components shall be combined into one numerical score using a documented formula identified by the Algorithm Version. | Essential | AC-MAT-09 |
| FR-MAT-05 | Only Explicit, Inferred – Accepted and Candidate-added skills shall contribute to the skill-based component. Unaccepted Inferred skills shall be excluded (D-33). | Essential | AC-REV-03 |
| FR-MAT-06 | Matching shall consider only active, in-scope listings (FR-ING-07, FR-ING-11). | Essential | AC-MAT-07 |
| FR-MAT-07 | When a resume becomes the Default Resume through automatic assignment (FR-RES-11), the system shall automatically create a Matching Run for its first Profile Revision. That run's results are **Provisional** (D-10, D-35). | Essential | AC-MAT-01 |
| FR-MAT-08 | When the candidate confirms a Profile Revision of the **Default Resume**, the system shall automatically create a new Matching Run for the confirmed revision. Its results are not provisional. Earlier runs are never relabelled (resolution of OD-21). | Essential | AC-MAT-02 |
| FR-MAT-09 | The candidate shall be able to start a Matching Run manually for the latest Profile Revision of any successfully processed resume. | Essential | AC-MAT-03 |
| FR-MAT-10 | Every Matching Run shall record: candidate ID; resume ID; Original Resume File ID and content hash; Profile Revision ID; that revision's confirmation state at run time; Algorithm Version; Model Version(s); run timestamp; and run status (D-28). | Essential | AC-MAT-04 |
| FR-MAT-11 | Matching Runs shall run asynchronously, with the status values `queued`, `running`, `completed` and `failed`. A run's results shall become visible only when the run is `completed`. | Essential | AC-MAT-11 |
| FR-MAT-12 | Re-running with identical inputs (same Resume Version, job set, Algorithm Version and Model Version) should produce identical scores and ranking. | Deferrable | AC-MAT-08 |
| FR-MAT-13 | In the MVP, Matching Runs shall be created only by the triggers in FR-MAT-07, FR-MAT-08 and FR-MAT-09. Ingesting new listings shall not trigger re-matching. | Essential | AC-MAT-16 |
| FR-MAT-14 | For resumes that are not the Default Resume, neither extraction nor confirmation shall trigger a Matching Run. The UI shall offer **Generate matches** instead. Setting a resume as the Default Resume manually shall not by itself trigger a run (D-35). | Essential | AC-MAT-10 |
| FR-MAT-15 | Automatic re-matching when new listings arrive or when the Algorithm/Model Version changes. | Future | — |

### 6.10 Ranked Job Recommendations (`FR-REC`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-REC-01 | The system shall show the results of the latest completed Matching Run for the selected resume, ordered by score in descending order. | Essential | AC-MAT-05 |
| FR-REC-02 | Each recommendation shall show job title, company, location (including remote status), employment type, experience level, score, qualitative category and a short match summary. | Essential | AC-MAT-13 |
| FR-REC-03 | The score shall be displayed on a fixed scale (proposed: 0–100). | Essential | AC-MAT-05 |
| FR-REC-04 | The qualitative category shall be derived from the score using thresholds defined in the Algorithm Version configuration (labels: OD-23). Until calibration (EV-CAL-02) is complete, the thresholds shall be documented as **uncalibrated**. | Essential | AC-MAT-05 |
| FR-REC-05 | No UI text shall describe scores as probabilities or as likelihood of hiring or selection. Score help text shall state, in plain language, that the score reflects relevance between the profile and the job description. | Essential | AC-MAT-06 |
| FR-REC-06 | Provisional results shall carry a persistent label stating that the profile is unconfirmed, with a link to review and confirm it. | Essential | AC-MAT-14 |
| FR-REC-07 | The candidate should be able to apply the browsing filters (FR-BRW-03 to FR-BRW-07) to recommendations. | Deferrable | AC-MAT-17 |
| FR-REC-08 | The system should support a minimum score cut-off or maximum list length (OD-24). Until then, recommendations are paginated (NFR-PERF-06). | Deferrable | AC-MAT-18 |
| FR-REC-09 | The candidate shall be able to switch the recommendation view between their resumes. A resume with no runs shows a **Generate matches** action. | Essential | AC-MAT-15 |

### 6.11 Explainable Matching Results (`FR-EXP`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-EXP-01 | Every Match Result shall include an explanation of why the job matches. | Essential | AC-EXP-07 |
| FR-EXP-02 | The explanation shall list matched required skills and matched preferred skills separately. | Essential | AC-EXP-01 |
| FR-EXP-03 | Each matched skill shall show its evidence type. Explicit skills shall reference the supporting resume content (for example, the project or experience entry). | Essential | AC-EXP-02 |
| FR-EXP-04 | The explanation should show the breakdown of the score into its semantic and skill-based components, in plain language. | Deferrable | AC-EXP-08 |
| FR-EXP-05 | Explanations shall cite only content present in the Profile Revision and the listing used for the run. | Essential | AC-EXP-03 |
| FR-EXP-06 | Explanations shall be stored with the Match Result, so that historical explanations remain exactly as generated. | Essential | AC-EXP-05 |
| FR-EXP-07 | Explanations shall be produced by deterministic templates that are populated only from the stored match evidence (matched skills, evidence references, missing skills and score components). No generative model shall be used in the explanation path (D-34). Templates are part of the Algorithm Version. | Essential | AC-EXP-06 |
| FR-EXP-08 | AI-generated natural-language explanations. | Future | — |

### 6.12 Skill Gap Analysis (`FR-GAP`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-GAP-01 | Each Match Result shall list **missing required skills**: skills the job requires that are absent from the scoring-eligible skills of the Profile Revision (FR-MAT-05). | Essential | AC-EXP-01 |
| FR-GAP-02 | Each Match Result shall list **missing preferred skills** separately from missing required skills. | Essential | AC-EXP-01 |
| FR-GAP-03 | The system should identify **weaker skills** (definition: OD-26). | Deferrable | AC-EXP-09 |
| FR-GAP-04 | Skill gap analysis shall be descriptive only. It shall not recommend courses, learning resources or resume rewrites. | Essential | AC-EXP-04 |
| FR-GAP-05 | Skill gap results shall be stored with the Match Result. | Essential | AC-EXP-05 |

### 6.13 Saved Jobs (`FR-SAV`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-SAV-01 | The candidate shall be able to save a job from recommendations, browsing and the job detail page. | Essential | AC-SAV-01 |
| FR-SAV-02 | Saving an already saved job shall have no further effect. | Essential | AC-SAV-01 |
| FR-SAV-03 | The candidate shall be able to view saved jobs, newest first. | Essential | AC-SAV-02 |
| FR-SAV-04 | The candidate shall be able to remove a saved job. | Essential | AC-SAV-02 |
| FR-SAV-05 | Saved jobs that become inactive shall remain listed, labelled as no longer active (subject to OD-16). | Essential | AC-SAV-03 |
| FR-SAV-06 | The candidate shall be able to open the original application URL from a saved job, in a new browser tab. | Essential | AC-SAV-06 |
| FR-SAV-07 | The system shall not track application status and shall not submit applications (D-26). | Essential | AC-SAV-04 |

### 6.14 Match History (`FR-HIS`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| FR-HIS-01 | The candidate shall be able to list their previous Matching Runs. Each entry shows run date, resume name, Resume Version (file hash prefix and Profile Revision identifier), confirmation state, Algorithm Version, Model Version and result count. | Essential | AC-HIS-01 |
| FR-HIS-02 | The candidate shall be able to open a previous run and see its ranked results, scores, categories, explanations and skill gaps exactly as generated. | Essential | AC-HIS-02 |
| FR-HIS-03 | Matching Runs and Match Results shall be immutable. Re-matching always creates a new run. | Essential | AC-HIS-03 |
| FR-HIS-04 | Historical results should indicate when a referenced job is now inactive or has changed since the run (FR-CAT-07). | Deferrable | AC-HIS-05 |
| FR-HIS-05 | The candidate should be able to filter history by resume. | Deferrable | AC-HIS-06 |
| FR-HIS-06 | Deleting an individual Matching Run from history. | Future | — |

---

## 7. User Journeys

### 7.1 New Candidate Registration and Onboarding

**Actor:** Unregistered visitor. **Requirements:** FR-AUTH-01–07, FR-PROF-01, NFR-PRIV-05.

1. The visitor opens SkillBridge and selects **Register**.
2. The visitor enters an email address, password and display name.
3. The system validates the input: email format, password policy, and that the email is not already registered.
4. The system creates the account. There is no email verification step in the MVP (FR-AUTH-08 is Future).
5. The candidate is signed in and sees an onboarding screen explaining:
   - what SkillBridge does;
   - how resumes are processed, including any third-party AI processing (NFR-PRIV-05);
   - that match scores reflect relevance, not hiring probability.
6. The candidate is prompted to upload their first resume (continues in 7.2).

**Failure paths:**
- The email is already registered: the candidate is told and offered login.
- The password fails the policy: the unmet rules are shown.

### 7.2 Resume Upload and AI Extraction

**Actor:** Authenticated candidate. **Requirements:** FR-RES-01–08, FR-RES-10–11, FR-EXT-01–08, FR-EXT-11–12, FR-MAT-07, FR-MAT-14.

1. The candidate selects **Upload resume**, chooses a PDF or DOCX file and optionally enters a name.
2. The client performs a preliminary type and size check. The server performs the authoritative validation (NFR-FILE).
3. The system stores the Original Resume File, computes its hash, and creates the resume record with status `uploaded`.
4. Extraction starts automatically and the status becomes `processing`. This happens for every resume, first or additional. The candidate sees the status and may leave the page.
5. Extraction succeeds: the first Profile Revision is created and the status becomes `extracted`.
6. What happens next depends on whether a default exists:
   - **No Default Resume exists** (for example, the first resume): this resume becomes the Default Resume, and a Matching Run is created automatically (continues in 7.4).
   - **A Default Resume already exists:** no Matching Run is created. The candidate is told extraction is complete and offered **Review profile** (7.3) and **Generate matches** (7.5).

**Failure paths:**
- Invalid type or size: the upload is rejected with a specific message and nothing is stored.
- Scanned or image-only PDF: the status becomes `failed` with a message explaining that such files are not supported and asking for a text-based PDF or DOCX.
- Any other extraction failure: the status becomes `failed` with a reason. In the MVP the candidate re-uploads the file. Automatic and manual retry (FR-EXT-09, FR-EXT-10) are Deferrable.

### 7.3 Candidate Profile Review and Confirmation

**Actor:** Authenticated candidate. **Requirements:** FR-REV-01–05, FR-REV-07–10, FR-MAT-08, FR-MAT-14.

1. The candidate opens the review screen for an `extracted` resume.
2. The system displays the profile sections. Each skill shows its evidence type as text or an icon.
3. The candidate:
   - corrects incorrect fields;
   - adds missing entries (added skills become Candidate-added);
   - removes incorrect entries;
   - accepts or rejects each Inferred skill.
4. The candidate selects **Save**. The fields are validated and a new Profile Revision is created. The Original Resume File is untouched.
5. The candidate selects **Confirm profile**. The revision is marked confirmed and the timestamp is recorded.
6. What happens next depends on the resume:
   - **Default Resume:** a new Matching Run is created automatically for the confirmed revision. Its results are not provisional.
   - **Other resume:** no run is created. The candidate is offered **Generate matches**.

**Alternative path:** The candidate confirms without editing. For the Default Resume, a new run is created for the same revision and is labelled confirmed. The earlier provisional run stays unchanged in history.

### 7.4 Automatic Generation of Job Recommendations

**Actor:** System, then candidate. **Requirements:** FR-MAT-01–07, FR-MAT-10–11, FR-REC-01–06, FR-EXP-01–07, FR-GAP-01–05.

1. A resume becomes the Default Resume through automatic assignment after successful extraction.
2. The system creates a Matching Run with status `queued`. The run references the resume, the Original Resume File ID and hash, the Profile Revision, the Algorithm Version and the Model Version.
3. The run executes:
   - the profile embedding is computed and job embeddings are reused;
   - the semantic and skill components are scored, with unaccepted Inferred skills excluded;
   - the scores are combined and the jobs ranked;
   - explanations and skill gaps are generated from templates.
4. The results are stored and the run becomes `completed`.
5. The candidate opens **Recommendations** and sees the ranked list with scores and categories.
6. Because the revision is unconfirmed, a persistent banner marks the results as provisional and links to the review screen.

**Failure path:** The run becomes `failed`, no partial results are shown, the candidate sees an error with **Try again** (a manual run, FR-MAT-09), and the failure is logged (NFR-LOG).

### 7.5 Selecting Another Resume and Generating New Matches

**Actor:** Authenticated candidate with two or more resumes. **Requirements:** FR-RES-10, FR-RES-12, FR-MAT-09, FR-MAT-14, FR-REC-09.

1. The candidate opens **Recommendations** and selects another resume from the resume selector.
2. If that resume has completed runs, the latest run's results are shown. Otherwise a **Generate matches** action is shown.
3. The candidate selects **Generate matches**. A new Matching Run is created for that resume's latest Profile Revision.
4. When the run completes, the ranked results are shown, labelled provisional or confirmed according to the revision used.
5. Optionally, the candidate selects **Set as default**. This changes the default but does not by itself start a run.

### 7.6 Browsing and Filtering Jobs Manually

**Actor:** Authenticated candidate. **Requirements:** FR-BRW-01–08, FR-BRW-10–11, FR-ING-15.

1. The candidate opens **Browse jobs** and sees active listings, paginated.
2. The candidate enters a keyword (for example, "data engineer").
3. The candidate applies any combination of filters: category, company, location (including "Remote (India-eligible)"), experience level and employment type.
4. The list shows only listings that match all the selected criteria.
5. The candidate opens a listing to see its details, source attribution and application link.
6. If there are no results, an empty state suggests removing some filters.

### 7.7 Viewing Job Match Explanations

**Actor:** Authenticated candidate. **Requirements:** FR-EXP-01–03, FR-EXP-05–07, FR-GAP-01–02, FR-GAP-04–05, FR-REV-08.

1. From the recommendations, the candidate opens a recommended job.
2. The system shows:
   - the score and category, with plain-language help text stating that the score measures relevance, not hiring probability;
   - matched required skills and matched preferred skills, each with its evidence type, and a reference to the supporting resume content for Explicit skills;
   - missing required skills and missing preferred skills;
   - the resume name, Resume Version and confirmation state the result is based on.
3. If the Deferrable requirements are implemented, the system also shows the score component breakdown (FR-EXP-04) and weaker skills (FR-GAP-03).

### 7.8 Saving and Removing Jobs

**Actor:** Authenticated candidate. **Requirements:** FR-SAV-01–07.

1. The candidate selects **Save** on a job in recommendations, browsing or the job detail page. The control changes to a saved state.
2. The candidate opens **Saved jobs** and sees all saved jobs, newest first. Inactive jobs are labelled as no longer active.
3. The candidate selects **Apply on source site**. The application URL opens in a new tab.
4. The candidate selects **Remove**, and the job leaves the list.

### 7.9 Revisiting Previous Match Results

**Actor:** Authenticated candidate. **Requirements:** FR-HIS-01–03.

1. The candidate opens **Match history**.
2. The system lists previous runs, newest first, with the fields in FR-HIS-01.
3. The candidate opens a run and sees its results, explanations and skill gaps exactly as stored.
4. If the Deferrable requirements are implemented, the candidate can filter by resume (FR-HIS-05), and inactive or changed jobs are labelled (FR-HIS-04).

### 7.10 Deleting a Resume

**Actor:** Authenticated candidate. **Requirements:** FR-RES-10–11, FR-RES-13–15.

1. The candidate selects **Delete** on a resume.
2. A confirmation dialog explains what will be deleted, including the effect on match history (per OD-08).
3. What happens next depends on the resume:
   - **Default Resume, and another successfully processed resume exists:** the dialog requires the candidate to choose the new Default Resume. Deletion cannot complete without that choice.
   - **Default Resume, and no other successfully processed resume exists:** deletion proceeds and the account has no Default Resume. The next resume to finish extraction successfully becomes the default (FR-RES-11).
   - **Not the Default Resume:** deletion proceeds after confirmation.
4. The file, its Profile Revisions and its profile embeddings are removed from active storage.

---

## 8. Non-functional Requirements

Numerical targets that have not been validated are marked **TBD** and listed in Section 13.5.

### 8.1 Security and Authentication (`NFR-SEC`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-SEC-01 | Passwords shall be stored only as salted hashes produced by an adaptive password-hashing algorithm (for example bcrypt or Argon2). Plaintext passwords shall never be stored or logged. | Essential | AC-AUTH-05 |
| NFR-SEC-02 | All client–server traffic shall use HTTPS/TLS in every deployed (non-local) environment. | Essential | AC-NFR-07 |
| NFR-SEC-03 | *Retired; merged into FR-AUTH-03.* | Retired | — |
| NFR-SEC-04 | Sessions and tokens shall expire (duration TBD). | Essential | AC-AUTH-09 |
| NFR-SEC-05 | Login and registration endpoints shall be rate-limited (limits TBD). | Essential | AC-AUTH-07 |
| NFR-SEC-06 | Secrets (database credentials, API keys, signing keys) shall come from environment configuration or a secrets manager, and shall never be committed to source control. | Essential | AC-NFR-06 |
| NFR-SEC-07 | All input shall be validated server-side. Database access shall use parameterized queries or an ORM. | Essential | AC-NFR-16 |
| NFR-SEC-08 | Standard web protections shall apply: CORS restricted to known origins; CSRF protection where cookies are used; Secure and HttpOnly flags on authentication cookies where cookies are used. | Essential | AC-NFR-07 |
| NFR-SEC-09 | Operator functions (ingestion) shall not be reachable through any candidate-accessible interface (FR-ING-03). | Essential | AC-ING-11 |

### 8.2 Resume Privacy and Authorization (`NFR-PRIV`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-PRIV-01 | Candidates shall only be able to access their own resumes, Profile Revisions, Matching Runs, Match Results and saved jobs. Authorization shall be enforced server-side on every request. | Essential | AC-NFR-01, AC-RES-08, AC-SAV-05, AC-HIS-04 |
| NFR-PRIV-02 | A request for another candidate's resource shall return 404, so that it does not reveal whether the resource exists. | Essential | AC-NFR-01, AC-RES-08 |
| NFR-PRIV-03 | Resume content and extracted profile content shall not appear in logs, error messages or analytics events. | Essential | AC-NFR-02 |
| NFR-PRIV-04 | Resume files shall not be publicly accessible through any URL. Access shall be only through authenticated, authorized endpoints. | Essential | AC-RES-12 |
| NFR-PRIV-05 | If resume content is sent to a third-party AI or embedding service, the candidate shall be informed before their first upload. The provider's data-retention and training-use terms shall be reviewed and documented. | Essential | AC-NFR-13 |
| NFR-PRIV-06 | **Release gate:** Personal-data handling shall be reviewed against India's Digital Personal Data Protection Act, 2023 and its applicable rules before public launch (OD-28). This does not block development. | Essential (release gate) | AC-REL-01 |
| NFR-PRIV-07 | Resume files should be encrypted at rest (OD-29). | Deferrable | AC-NFR-19 |

### 8.3 File Validation and Safe Storage (`NFR-FILE`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-FILE-01 | Uploads shall be validated as PDF or DOCX by file signature and content inspection. The extension or client-supplied MIME type alone is not sufficient. | Essential | AC-RES-02 |
| NFR-FILE-02 | A maximum upload size shall be enforced server-side (value TBD). | Essential | AC-RES-03 |
| NFR-FILE-03 | Stored files shall use system-generated names. User-supplied file names are stored only as metadata and are sanitized before display. | Essential | AC-RES-12 |
| NFR-FILE-04 | Files shall be stored outside any publicly served location (storage choice: OD-29). | Essential | AC-RES-12 |
| NFR-FILE-05 | Parsing shall tolerate malformed or malicious documents. A parser failure shall mark only that resume `failed` and shall not crash the service. DOCX parsing shall guard against decompression bombs. | Essential | AC-EXT-09 |
| NFR-FILE-06 | Parsing shall not execute embedded content (macros, scripts, embedded objects). | Essential | AC-EXT-09 |
| NFR-FILE-07 | Uploads should be scanned for malware before processing (OD-29). | Deferrable | AC-NFR-20 |

### 8.4 Performance and Responsiveness (`NFR-PERF`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-PERF-01 | Extraction, embedding, matching and ingestion shall run outside the HTTP request cycle. | Essential | AC-EXT-01, AC-MAT-11 |
| NFR-PERF-02 | The UI shall show the status of every asynchronous operation. | Essential | AC-EXT-01, AC-MAT-11 |
| NFR-PERF-03 | Upload-to-extracted duration shall be measured and logged. The target is **TBD** and will be set from measurements. | Essential (measure) | AC-NFR-09 |
| NFR-PERF-04 | Matching Run duration shall be measured and logged. The target is **TBD**. | Essential (measure) | AC-NFR-09 |
| NFR-PERF-05 | Browse, search and filter response times shall be measured. The target is **TBD**. Filter and search fields shall be indexed. | Essential | AC-NFR-09, AC-NFR-11 |
| NFR-PERF-06 | All list endpoints (jobs, recommendations, saved jobs, history) shall be paginated. | Essential | AC-NFR-18 |
| NFR-PERF-07 | Job embeddings shall be computed once per listing per embedding Model Version and reused across candidates. | Essential | AC-CAT-05 |

### 8.5 API Reliability and Rate Limiting (`NFR-API`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-API-01 | Ingestion shall respect each source's rate limits and quotas, configured per source in the Source Terms Record and not hard-coded. | Essential | AC-ING-16 |
| NFR-API-02 | Transient provider errors shall be retried with exponential backoff up to a maximum retry count (values TBD). | Essential | AC-ING-16 |
| NFR-API-03 | A provider outage or ingestion failure shall leave the existing catalogue and all candidate-facing features available. | Essential | AC-ING-08 |
| NFR-API-04 | Ingestion shall be idempotent: re-running it on the same data shall not create duplicates. | Essential | AC-ING-03 |
| NFR-API-05 | Timeouts and failures of external AI or embedding services shall be handled. The affected resume or run shall be marked `failed` with a user-facing status, and the service shall not crash. | Essential | AC-NFR-17 |
| NFR-API-06 | Per-user rate limits should apply to costly operations such as uploads and manual Matching Runs (limits TBD). | Deferrable | AC-NFR-21 |

### 8.6 Database Integrity (`NFR-DB`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-DB-01 | PostgreSQL shall be the system of record for users, resume metadata, Profile Revisions, the job catalogue, Matching Runs, Match Results, saved jobs and ingestion logs. | Essential | AC-NFR-11 |
| NFR-DB-02 | Foreign keys shall enforce relationships. Unique constraints shall exist on: user email; `(source, external_id)`; `(candidate, job)` in saved jobs. | Essential | AC-NFR-11, AC-CAT-02 |
| NFR-DB-03 | Schema changes shall be managed through versioned migrations. | Essential | AC-NFR-05 |
| NFR-DB-04 | Creating a Matching Run's results shall be transactional, so that a failed run never exposes partial results. | Essential | AC-MAT-11 |
| NFR-DB-05 | Profile Revisions, Matching Runs and Match Results shall be immutable after creation (enforced at least at the application layer). | Essential | AC-HIS-03 |
| NFR-DB-06 | Timestamps shall be stored in UTC with time-zone information and displayed in Indian Standard Time. | Essential | AC-NFR-10 |
| NFR-DB-07 | Scheduled backups should exist, with a tested restore procedure (frequency and retention TBD). | Deferrable | AC-NFR-22 |

### 8.7 Maintainability and Modularity (`NFR-MNT`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-MNT-01 | The backend shall be organized into modules with clear interfaces: authentication, resumes, extraction, profiles, ingestion, catalogue, matching, explanations, saved jobs and history. | Essential | AC-NFR-15 |
| NFR-MNT-02 | Job sources, extraction services and embedding models shall be accessed through adapter interfaces. | Essential | AC-NFR-15, AC-ING-14 |
| NFR-MNT-03 | Matching weights, category thresholds and explanation templates shall be configuration tied to an Algorithm Version. | Essential | AC-MAT-09, AC-NFR-15 |
| NFR-MNT-04 | Automated tests shall cover validation, within-source deduplication, scoring, authorization, Resume Version recording and immutability (coverage target TBD). | Essential | AC-NFR-14 |
| NFR-MNT-05 | API endpoints should be documented in a machine-readable specification (for example OpenAPI). | Deferrable | AC-NFR-23 |

### 8.8 Error Handling and Logging (`NFR-LOG`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-LOG-01 | User-facing errors shall be clear and actionable, and shall not expose stack traces or internal details. | Essential | AC-NFR-08 |
| NFR-LOG-02 | API errors shall use one consistent structured format with a machine-readable error code. | Essential | AC-NFR-08 |
| NFR-LOG-03 | Server logs shall include a request/correlation ID, timestamp, module and error category. They shall exclude resume content, passwords, tokens and personal data beyond pseudonymous IDs. | Essential | AC-NFR-02, AC-NFR-09 |
| NFR-LOG-04 | Extraction jobs, Matching Runs and ingestion runs shall log outcome and duration, so that the metrics in Section 11 can be computed. | Essential | AC-NFR-09 |
| NFR-LOG-05 | Failed asynchronous jobs shall be recorded with a failure reason. | Essential | AC-NFR-09 |

### 8.9 Data Deletion and Retention (`NFR-RET`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-RET-01 | *Retired; merged into FR-RES-15.* | Retired | — |
| NFR-RET-02 | Account deletion shall remove all of the candidate's personal data from active storage: account, resume files, Profile Revisions, profile embeddings, Matching Runs, Match Results and saved jobs. | Essential | AC-NFR-03 |
| NFR-RET-03 | Deletion from backups should follow a documented retention period (OD-30). | Deferrable | AC-NFR-22 |
| NFR-RET-04 | Profile embeddings are personal data and shall be deleted together with their Profile Revision. | Essential | AC-RES-10, AC-NFR-03 |
| NFR-RET-05 | Job listing retention shall comply with each source's retention obligations as recorded in its Source Terms Record (OD-16). | Essential | AC-REL-02 |
| NFR-RET-06 | Aggregate metrics may be retained after deletion only if they cannot be linked to the candidate. | Deferrable | AC-NFR-03 |

### 8.10 Accessibility and Usability (`NFR-UX`)

| ID | Requirement | Priority | Verified by |
|---|---|---|---|
| NFR-UX-01 | The web interface should be audited for, and conform to, WCAG 2.1 Level AA. | Deferrable | AC-NFR-24 |
| NFR-UX-02 | **Baseline accessibility:** All Essential journeys shall be completable using only the keyboard, with a visible focus indicator. Every form field shall have a programmatic label. Semantic HTML elements shall be used for headings, buttons, links and forms. | Essential | AC-NFR-04 |
| NFR-UX-03 | Information shall not be conveyed by colour alone. In particular, skill evidence types and score categories shall also use text or icons. | Essential | AC-NFR-04, AC-REV-01 |
| NFR-UX-04 | The interface shall be usable at mobile and desktop widths. | Essential | AC-NFR-12 |
| NFR-UX-05 | The MVP interface language is English. | Essential | AC-NFR-12 |
| NFR-UX-06 | Score and category help text shall use plain language suited to the target audience. | Essential | AC-MAT-06 |
| NFR-UX-07 | Asynchronous status changes should be announced to assistive technologies (for example, using ARIA live regions). | Deferrable | AC-NFR-25 |

---

## 9. AI Quality and Evaluation Plan

> **Status: planned.** This section describes evaluation methods SkillBridge **intends** to use. None of them are implemented yet, no evaluation results exist, and no performance improvement is claimed. Any comparison between systems is a hypothesis until measured.

### 9.1 Objectives

1. Measure whether semantic and hybrid matching rank relevant jobs better than a keyword baseline, on a small initial dataset.
2. Produce evidence for choosing the scoring weights, and later the category thresholds.
3. Verify that explanations are accurate and that their evidence can be traced.
4. Make the evaluation repeatable for every Algorithm Version or Model Version change.

### 9.2 Systems Under Comparison

| ID | System | Description | Priority |
|---|---|---|---|
| EV-SYS-01 | **Keyword baseline** | Lexical matching between profile text/skills and job text (for example TF-IDF or BM25). This is the reference point. | Essential |
| EV-SYS-02 | **Semantic similarity** | Ranking by embedding similarity alone (FR-MAT-02). | Essential |
| EV-SYS-03 | **Hybrid (semantic + skill-based)** | The full MVP scoring formula (FR-MAT-04). | Essential |

All three systems shall be evaluated on the same resumes, jobs and labels.

### 9.3 Initial Relevance Dataset

The initial dataset is deliberately small, so that one person can label it within the MVP window. Its limitations shall be documented (EV-DATA-11).

| ID | Requirement | Priority |
|---|---|---|
| EV-DATA-01 | A relevance dataset of (resume profile, job listing) pairs shall be labelled manually by the project team. | Essential |
| EV-DATA-02 | Evaluation resumes shall be synthetic, or used with the explicit consent of their owner (source: OD-32). | Essential |
| EV-DATA-03 | Labels shall use a graded scale. Proposed: 0 = not relevant, 1 = partially relevant, 2 = relevant, 3 = highly relevant. | Essential |
| EV-DATA-04 | Short written labelling guidelines shall exist before labelling starts, so that labels are applied consistently. | Essential |
| EV-DATA-05 | A second annotator should label a subset, and inter-annotator agreement (for example Cohen's kappa) should be reported. | Deferrable |
| EV-DATA-06 | The dataset should include at least one resume targeting each of the seven categories (D-05), where the catalogue contains listings for that category. | Essential |
| EV-DATA-07 | **Initial size (proposed):** 10–20 resumes. For each resume, the top 10 jobs from each of the three systems are pooled and the union is labelled. This caps the work at about 30 judgements per resume (≤ 600 in total), which one person can manage. Pooling is a standard technique for evaluating ranked retrieval. The final number shall be recorded with its rationale. | Essential |
| EV-DATA-08 | Weights shall be tuned on a subset of resumes, and metrics reported on the remaining resumes. If the dataset is too small for a meaningful split, results shall be reported as **exploratory**. | Essential |
| EV-DATA-09 | The dataset shall be versioned, and every evaluation report shall reference its version. | Essential |
| EV-DATA-10 | An expanded dataset with more resumes, more annotators and external annotators. | Future |
| EV-DATA-11 | Every evaluation report shall state its limitations, at minimum: small sample size; single-annotator labels (unless EV-DATA-05 is done); annotators are also the system's developers; recall is measured only against the pooled set; and the sample job data may not represent production data. | Essential |

### 9.4 Ranking Metrics

| ID | Metric | Definition | Notes | Priority |
|---|---|---|---|---|
| EV-MET-01 | **Precision@K** | Fraction of the top-K jobs labelled relevant. | Relevance cut-off (proposed): label ≥ 2. | Essential |
| EV-MET-02 | **Recall@K** | Fraction of the known relevant jobs for a resume that appear in the top K. | Computed against the relevant jobs in the **pooled** set only, so it overestimates true recall. This is a documented limitation. | Essential |
| EV-MET-03 | **NDCG@K** | Normalized Discounted Cumulative Gain at K, using the graded labels. | Primary ranking metric. | Essential |

- Values of K: proposed K = 5 and K = 10, to be checked against how many results the final UI shows without scrolling.
- Metrics shall be reported in aggregate, and per category where the sample size allows.

### 9.5 Score Calibration

| ID | Requirement | Priority |
|---|---|---|
| EV-CAL-01 | The relationship between score and human relevance label should be analysed on the labelled data. | Deferrable |
| EV-CAL-02 | Category thresholds (FR-REC-04) should be set from that analysis. | Deferrable |
| EV-CAL-03 | Calibration should be repeated whenever the Algorithm Version or Model Version changes. | Deferrable |
| EV-CAL-04 | Scores and categories describe relevance only. They shall never be communicated as a probability of hiring (D-23). | Essential |
| EV-CAL-05 | Until EV-CAL-02 is complete, the initial thresholds shall be recorded as **uncalibrated** in the Algorithm Version configuration and documentation. No document or UI text shall describe them as calibrated. | Essential |

### 9.6 Explanation Quality and Evidence Traceability

| ID | Requirement | Priority |
|---|---|---|
| EV-EXP-01 | **Traceability check (automated):** For the evaluation runs, every Explicit skill cited in an explanation shall resolve to a source reference in the Profile Revision. Target: 100%, because this is a correctness property of template-based explanations. | Essential |
| EV-EXP-02 | **Evidence-type check (automated):** No skill lacking a resume source reference shall be labelled Explicit. | Essential |
| EV-EXP-03 | **Gap check (automated):** Missing-skill lists shall equal the job's required/preferred skills minus the scoring-eligible profile skills. | Essential |
| EV-EXP-04 | **Faithfulness review:** Human review of a sample of explanations against the score components, using a rubric (TBD). | Deferrable |
| EV-EXP-05 | **Understandability:** A small informal session in which target users say whether they understand why a job was recommended (M-08). | Deferrable |

### 9.7 Extraction Quality

| ID | Requirement | Priority |
|---|---|---|
| EV-EXT-01 | Extraction accuracy shall be measured on the evaluation resumes (EV-DATA-07) against hand-annotated expected output, reporting per-field precision and recall for skills, education, experience and projects. | Essential |
| EV-EXT-02 | The evaluation resumes shall include both PDF and DOCX files and, where available, more than one layout (for example single-column and two-column). | Essential |

### 9.8 Evaluation Process

1. Write the labelling guidelines (EV-DATA-04).
2. Prepare the evaluation resumes and their expected extraction output (EV-DATA-02, EV-EXT-01).
3. Run the three systems, pool their top-K results and label the pool (EV-DATA-07).
4. Tune the hybrid weights on the tuning subset only (EV-DATA-08).
5. Compute P@K, R@K and NDCG@K for all three systems on the reporting subset.
6. Run the automated explanation checks (EV-EXP-01 to EV-EXP-03).
7. Publish an evaluation report containing the dataset version, Algorithm Version, Model Version, results and limitations (EV-DATA-11). The report states whether the hybrid system outperformed the baseline **on this data**, without generalizing beyond it.

---

## 10. MVP Exclusions

The following are explicitly **out of scope** for the MVP. They shall not be implemented, partially implemented, or required by any MVP acceptance criterion.

| ID | Exclusion | Notes |
|---|---|---|
| EX-01 | Recruiter dashboards | No recruiter-facing UI. |
| EX-02 | Recruiter marketplace | No recruiter accounts, candidate search by recruiters, or two-sided marketplace. |
| EX-03 | Automatic job applications | SkillBridge only links to external application URLs. |
| EX-04 | Application status tracking | Saved jobs are bookmarks only. |
| EX-05 | Resume rewriting | No AI-generated changes or improvement suggestions for resume content. |
| EX-06 | Interview preparation | Not provided. |
| EX-07 | Cover letter generation | Not provided. |
| EX-08 | Job scraping without permission | Listings come only from sources whose terms permit the use. |
| EX-09 | Model fine-tuning | Pre-trained models only. |
| EX-10 | Autonomous AI agents | No agents acting on the candidate's behalf. |
| EX-11 | International job-market support | India only (D-02), plus remote roles explicitly open to candidates in India (D-32). |

Related boundaries implied by the decisions above:

- Non-technical job categories (D-03) and mid-level or senior roles (D-04, D-06) are excluded.
- Learning-resource or course recommendations are excluded (FR-GAP-04).

Requirements marked **Future** in Section 6 are post-MVP enhancements. They are not exclusions, but they are not built in the MVP.

---

## 11. Success Metrics

> **Status:** All targets are **proposed** or **TBD**. No baselines exist yet. Targets shall be set only after baseline measurement.

| ID | Metric | Definition | Source | Measured in MVP? | Target |
|---|---|---|---|---|---|
| M-01 | **Resume processing success rate** | Valid uploads reaching `extracted` ÷ valid uploads. Reported separately: the share failing with `unsupported_no_text`. | Extraction logs (NFR-LOG-04) | Yes | TBD after baseline |
| M-02 | **Extraction accuracy** | Per-field precision and recall (EV-EXT-01). | Offline evaluation | Yes | TBD after baseline |
| M-03 | **Precision@K** | EV-MET-01 for each system. | Offline evaluation | Yes | No target. Hypothesis to test: hybrid > keyword baseline. |
| M-04 | **NDCG@K** | EV-MET-03 for each system. | Offline evaluation | Yes | No target. Hypothesis to test: hybrid > keyword baseline. |
| M-05 | **Recall@K** | EV-MET-02 (pooled) for each system. | Offline evaluation | Yes | No target |
| M-06 | **Job data freshness** | Share of active listings refreshed within the freshness window; median age of active listings. | Catalogue timestamps (FR-ING-08) | After provider selection | Window TBD (OD-13) |
| M-07 | **Job ingestion success rate** | Successful runs ÷ attempted runs; accepted listings ÷ fetched listings. | Ingestion run logs (FR-ING-14) | Yes (sample data); production after provider selection | TBD |
| M-08 | **Explanation understandability** | Share of test users who correctly state why a job was recommended and which skills are missing. | Informal session (EV-EXP-05) | Deferred | TBD |
| M-09 | **Evidence traceability rate** | EV-EXP-01 result. | Automated check | Yes | 100% (correctness property) |
| M-10 | **Profile confirmation rate** | Candidates with at least one confirmed revision ÷ candidates with at least one extracted resume. | Database query | Yes (pilot users, if any) | TBD |
| M-11 | **Matching run success rate** | Completed runs ÷ started runs. | Matching run logs | Yes | TBD after baseline |

---

## 12. Acceptance Criteria

A module is complete when all of its **Essential** criteria pass in a test environment. **Deferrable** criteria apply only if the corresponding requirement is implemented. **Release-gate** criteria must pass before public launch. Criteria that depend on a TBD value pass once that value is set and enforced.

### 12.1 Authentication (`AC-AUTH`)

| ID | Criterion | Tier |
|---|---|---|
| AC-AUTH-01 | A new user can register with a valid email, a compliant password and a display name, and can then log in. | Essential |
| AC-AUTH-02 | Registering an already-registered email fails, and no second account is created. | Essential |
| AC-AUTH-03 | A wrong password and an unknown email produce identical error responses. | Essential |
| AC-AUTH-04 | Every candidate-specific endpoint returns 401 when called without valid authentication. | Essential |
| AC-AUTH-05 | Inspecting the database shows no plaintext passwords. Stored values are hashes produced by the configured algorithm. | Essential |
| AC-AUTH-06 | After logout, the previous session or token cannot access protected endpoints, within the limits of the chosen mechanism. | Essential |
| AC-AUTH-07 | Failed logins beyond the configured limit are rate-limited. | Essential |
| AC-AUTH-08 | A password violating the policy is rejected, and the response names the rule that was violated. | Essential |
| AC-AUTH-09 | An expired session or token is rejected with 401. | Essential |
| AC-AUTH-10 | Password reset: a reset token works once, stops working after expiry, and cannot be reused. | Deferrable |

### 12.2 Candidate Profile (`AC-PROF`)

| ID | Criterion | Tier |
|---|---|---|
| AC-PROF-01 | A candidate can view their display name and email, and can change the display name. The email cannot be changed. | Essential |
| AC-PROF-02 | Editing the Structured Profile of resume A does not change the Structured Profile of resume B. | Essential |
| AC-PROF-03 | The Account Profile area shows the Default Resume and its confirmation state. | Deferrable |

### 12.3 Resume Upload and Management (`AC-RES`)

| ID | Criterion | Tier |
|---|---|---|
| AC-RES-01 | A valid PDF and a valid DOCX can each be uploaded. Each appears in the resume list with name, upload date, processing status, confirmation status and default indicator. | Essential |
| AC-RES-02 | A non-PDF file renamed to `.pdf`, and a non-DOCX file renamed to `.docx`, are both rejected. | Essential |
| AC-RES-03 | A file over the size limit is rejected with a specific error, and nothing is stored. | Essential |
| AC-RES-04 | The first resume to finish extraction successfully becomes the Default Resume. A resume whose extraction failed never becomes the default. | Essential |
| AC-RES-05 | A candidate can rename a resume, set another processed resume as default, and delete a resume after confirmation. Cancelling the confirmation keeps the resume. | Essential |
| AC-RES-06 | Whenever the candidate has at least one processed resume, exactly one resume is the default. | Essential |
| AC-RES-07 | The hash of the stored Original Resume File matches the hash recorded at upload, both after extraction and after several profile edits. | Essential |
| AC-RES-08 | Candidate A's attempts to list, view, rename or delete candidate B's resumes each return 404. | Essential |
| AC-RES-09 | Deleting the default when another processed resume exists cannot complete until a new default is chosen. Deleting the only processed resume leaves no default, and the next resume to finish extraction successfully becomes the default. | Essential |
| AC-RES-10 | After a resume is deleted, its file, Profile Revisions and profile embeddings can no longer be retrieved from active storage. | Essential |
| AC-RES-11 | A resume uploaded without a name is listed under its original file name. | Essential |
| AC-RES-12 | Stored files have system-generated names and are not reachable through any unauthenticated URL. Displayed file names are sanitized. | Essential |
| AC-RES-13 | A candidate can download their own Original Resume File, and the downloaded bytes match the uploaded hash. | Deferrable |
| AC-RES-14 | An upload beyond the maximum resume count is rejected with a clear message. | Deferrable |

### 12.4 Extraction (`AC-EXT`)

| ID | Criterion | Tier |
|---|---|---|
| AC-EXT-01 | The upload request returns before extraction finishes. The status then moves `uploaded` → `processing` → `extracted`, and the UI shows each state. | Essential |
| AC-EXT-02 | For every test resume, the profile contains each FR-EXT-04 field that is present in the resume. | Essential |
| AC-EXT-03 | Every extracted skill is either Explicit (with a source reference) or Inferred. | Essential |
| AC-EXT-04 | An image-only PDF results in `failed` with reason `unsupported_no_text` and a message asking for a text-based PDF or DOCX. | Essential |
| AC-EXT-05 | The first Profile Revision records the extraction method/model version. | Essential |
| AC-EXT-06 | Known aliases in a test fixture (for example "ReactJS" and "React.js") are normalized to one canonical skill. | Essential |
| AC-EXT-07 | On the evaluation resumes, no non-inferred extracted field is missing from the resume text. | Essential |
| AC-EXT-08 | A second resume uploaded by the same candidate is extracted automatically, without any further action from the candidate. | Essential |
| AC-EXT-09 | A corrupt PDF, a DOCX decompression-bomb fixture and a macro-enabled document each produce `failed` for that resume only. The service keeps handling other requests, and no embedded content is executed. | Essential |
| AC-EXT-10 | An adapter-level test confirms that requests to an external extraction service contain only resume content, with no credentials or other account data. | Essential |
| AC-EXT-11 | A simulated transient failure is retried up to the configured limit before the resume is marked `failed`. | Deferrable |
| AC-EXT-12 | A candidate can retry a `failed` resume, and a successful retry produces a Profile Revision. | Deferrable |

### 12.5 Profile Review and Correction (`AC-REV`)

| ID | Criterion | Tier |
|---|---|---|
| AC-REV-01 | Each skill's evidence type is shown as text or an icon, and remains distinguishable without colour. | Essential |
| AC-REV-02 | A candidate can add, edit and delete entries in every section. Saving creates a new Profile Revision, and the earlier revision still exists. | Essential |
| AC-REV-03 | Unaccepted and rejected Inferred skills do not change any score in a subsequent Matching Run. Accepting one does change the skill component when the job requires that skill. | Essential |
| AC-REV-04 | Confirming a revision records a timestamp, and results from runs on that revision are not labelled provisional. | Essential |
| AC-REV-05 | Editing a confirmed revision produces a new, unconfirmed revision. | Essential |
| AC-REV-06 | Invalid edits (for example, an end date before the start date) are rejected with field-level messages. | Essential |
| AC-REV-07 | An accepted Inferred skill is displayed as "Inferred – Accepted", never as Explicit. | Essential |
| AC-REV-08 | After extraction completes, the candidate can open the review screen for that resume. | Essential |
| AC-REV-09 | The review screen shows the source resume text alongside the extracted fields. | Deferrable |

### 12.6 Job Ingestion (`AC-ING`)

| ID | Criterion | Tier |
|---|---|---|
| AC-ING-01 | Ingesting the sample dataset produces listings containing every FR-ING-04 field present in the source data. | Essential |
| AC-ING-02 | Listings missing a mandatory field are rejected and appear in the run log with a reason. | Essential |
| AC-ING-03 | Ingesting the same data twice creates no duplicates. Changed fields on a re-ingested listing update the existing record. | Essential |
| AC-ING-04 | Cross-source duplicates, as defined by the OD-14 rule, are merged or suppressed. | Deferrable |
| AC-ING-05 | Out-of-scope fixtures (outside India, non-technical, unsupported category or seniority) are excluded. A remote listing explicitly open to candidates in India is included and flagged remote. A remote listing not open to candidates in India is excluded. | Essential |
| AC-ING-06 | Every stored listing has a source, external ID, application URL, first-ingested timestamp and last-refreshed timestamp. | Essential |
| AC-ING-07 | Listings reported closed or expired, or older than the age threshold, become inactive and disappear from browsing and from new runs. | Essential |
| AC-ING-08 | With a simulated provider failure, the existing catalogue stays intact and browsable, and the failure is logged. | Essential |
| AC-ING-09 | When a Source Terms Record disallows storage, no description and no embedding is persisted for that source. | Essential |
| AC-ING-10 | Sample listings are flagged as sample data and are excluded when production mode is configured. | Essential |
| AC-ING-11 | Ingestion runs through the operator command, and no candidate-accessible endpoint can trigger it. | Essential |
| AC-ING-12 | Each run produces a log entry with all the FR-ING-14 counts. | Essential |
| AC-ING-13 | Job skills are normalized to the shared taxonomy, with required and preferred skills stored separately. | Essential |
| AC-ING-14 | A second test adapter can be added without changing the catalogue, matching or browsing code. | Essential |
| AC-ING-15 | Ingestion refuses to run a production source whose Source Terms Record is incomplete. | Essential |
| AC-ING-16 | Against a mock provider, ingestion stays within the configured rate limit and retries transient errors with backoff, up to the configured maximum. | Essential |
| AC-ING-17 | Scheduled ingestion runs at the configured frequency without manual action. | Deferrable |

### 12.7 Catalogue (`AC-CAT`)

| ID | Criterion | Tier |
|---|---|---|
| AC-CAT-01 | A listing keeps the same internal ID after re-ingestion. | Essential |
| AC-CAT-02 | Inserting a duplicate `(source, external_id)` directly fails at the database level. | Essential |
| AC-CAT-03 | Each listing embedding records its Model Version. Changing the configured embedding model marks existing embeddings as stale. | Essential |
| AC-CAT-04 | A listing referenced by a saved job or a Match Result cannot be hard-deleted. | Essential |
| AC-CAT-05 | Running matching for two candidates does not recompute embeddings for listings that already have current ones. | Essential |
| AC-CAT-06 | A content change to a listing updates its content-changed timestamp. | Deferrable |

### 12.8 Browsing, Search and Filtering (`AC-BRW`)

| ID | Criterion | Tier |
|---|---|---|
| AC-BRW-01 | The browse page lists only active listings, paginated. | Essential |
| AC-BRW-02 | A keyword search returns listings whose title, company or description contains the keyword. | Essential |
| AC-BRW-03 | Each filter (category, company, location including "Remote (India-eligible)", experience level, employment type) returns only matching listings. | Essential |
| AC-BRW-04 | Combined filters and a keyword return only listings that satisfy all of them. | Essential |
| AC-BRW-05 | A query with no results shows the empty state. | Essential |
| AC-BRW-06 | The detail page shows the normalized fields, source attribution where required, and an application link that opens in a new tab. | Essential |
| AC-BRW-07 | Sorting by posting date orders results newest first. | Deferrable |
| AC-BRW-08 | The detail page shows the score and explanation when a Match Result exists for the selected resume. | Deferrable |

### 12.9 Matching and Recommendations (`AC-MAT`)

| ID | Criterion | Tier |
|---|---|---|
| AC-MAT-01 | When the first resume finishes extraction successfully, a Matching Run is created automatically, and its results are labelled provisional. | Essential |
| AC-MAT-02 | Confirming a Default Resume revision creates a new run whose results are not labelled provisional. The earlier provisional run is unchanged. | Essential |
| AC-MAT-03 | A candidate can select a non-default processed resume and generate a run for it. | Essential |
| AC-MAT-04 | Every run stores the resume ID, Original Resume File ID and hash, Profile Revision ID, confirmation state, Algorithm Version, Model Version and timestamp. | Essential |
| AC-MAT-05 | Results are ordered by descending score. Each shows a score on the defined scale and a category consistent with the configured thresholds. | Essential |
| AC-MAT-06 | A review of all score-related UI text finds no wording about probability or likelihood, and finds plain-language relevance help text. | Essential |
| AC-MAT-07 | Inactive and out-of-scope listings never appear in new runs. | Essential |
| AC-MAT-08 | Two runs with identical inputs produce identical scores and ranking. | Deferrable |
| AC-MAT-09 | Changing any weight, threshold or template requires, and records, a new Algorithm Version. | Essential |
| AC-MAT-10 | Extraction of an additional resume, confirmation of a non-default resume, and manually setting a new default each create no run. | Essential |
| AC-MAT-11 | A run moves through `queued`, `running`, `completed` and `failed` as appropriate, and the UI shows its status. A failed run exposes no results. | Essential |
| AC-MAT-12 | Unit tests: (a) with all else equal, a job whose required skills all match scores a higher skill component than a job whose preferred skills all match; (b) the semantic component is higher for a semantically related job than for an unrelated one, using fixtures. | Essential |
| AC-MAT-13 | Each recommendation shows all the FR-REC-02 fields. | Essential |
| AC-MAT-14 | Provisional results show a persistent banner linking to profile review. The confirmation state is visible on the results. | Essential |
| AC-MAT-15 | The candidate can switch the recommendation view between resumes. A resume with no runs shows **Generate matches**. | Essential |
| AC-MAT-16 | Ingesting new listings creates no Matching Run. | Essential |
| AC-MAT-17 | Browsing filters applied to recommendations return only matching results. | Deferrable |
| AC-MAT-18 | The configured cut-off or list length is applied. | Deferrable |


### 12.10 Explanations and Skill Gaps (`AC-EXP`)

| ID | Criterion | Tier |
|---|---|---|
| AC-EXP-01 | Every Match Result shows four separate lists: matched required skills, matched preferred skills, missing required skills and missing preferred skills. | Essential |
| AC-EXP-02 | Every matched skill shows its evidence type, and Explicit skills link to their supporting resume content. | Essential |
| AC-EXP-03 | Every skill cited in an explanation exists in the Profile Revision used for the run (automated check, EV-EXP-01). | Essential |
| AC-EXP-04 | Skill gap output contains no course, learning-resource or resume-rewrite recommendations. | Essential |
| AC-EXP-05 | After the profile or job changes, an old run still shows its explanation and skill gaps exactly as originally stored. | Essential |
| AC-EXP-06 | Identical match evidence produces identical explanation text, and the explanation path makes no calls to a generative model. | Essential |
| AC-EXP-07 | Every Match Result in a completed run has a non-empty explanation. | Essential |
| AC-EXP-08 | The score component breakdown is shown in plain language. | Deferrable |
| AC-EXP-09 | Weaker skills are listed according to the OD-26 definition. | Deferrable |

### 12.11 Saved Jobs (`AC-SAV`)

| ID | Criterion | Tier |
|---|---|---|
| AC-SAV-01 | A job can be saved from recommendations, browsing and the detail page. Saving it twice gives one entry. | Essential |
| AC-SAV-02 | Saved jobs are listed newest first. A removed job disappears from the list. | Essential |
| AC-SAV-03 | A saved job that becomes inactive remains listed with an "inactive" label. | Essential |
| AC-SAV-04 | No application-status controls and no automatic-apply functionality exist. | Essential |
| AC-SAV-05 | Candidate A cannot view or modify candidate B's saved jobs (404). | Essential |
| AC-SAV-06 | **Apply on source site** opens the original application URL in a new tab. | Essential |

### 12.12 Match History (`AC-HIS`)

| ID | Criterion | Tier |
|---|---|---|
| AC-HIS-01 | The history page lists all of the candidate's runs with the FR-HIS-01 fields. | Essential |
| AC-HIS-02 | After a newer run is generated for the same resume, a past run still shows its original results. | Essential |
| AC-HIS-03 | Automated tests confirm that no operation modifies an existing Profile Revision, Matching Run or Match Result. | Essential |
| AC-HIS-04 | Candidate A cannot access candidate B's history (404). | Essential |
| AC-HIS-05 | Inactive or changed jobs in past runs are labelled. | Deferrable |
| AC-HIS-06 | History can be filtered by resume. | Deferrable |

### 12.13 Cross-cutting (`AC-NFR`)

| ID | Criterion | Tier |
|---|---|---|
| AC-NFR-01 | Automated authorization tests confirm that cross-candidate access returns 404 for every candidate-owned resource type. | Essential |
| AC-NFR-02 | Logs from a full test journey contain no resume text, extracted profile content, passwords or tokens. | Essential |
| AC-NFR-03 | After account deletion, database queries and storage checks find no candidate-owned records, files or embeddings, and no retained metric links back to the candidate. | Essential |
| AC-NFR-04 | A keyboard-only walkthrough completes every Essential journey with a visible focus indicator. Every form field has a programmatic label. Evidence types and categories are distinguishable without colour. | Essential |
| AC-NFR-05 | Applying all migrations to an empty database produces the full schema. | Essential |
| AC-NFR-06 | A secret scan of the repository finds no committed credentials, and the application reads its secrets from configuration. | Essential |
| AC-NFR-07 | The deployed environment serves only HTTPS. A request from an unlisted origin is refused by CORS. | Essential |
| AC-NFR-08 | API errors follow the standard structure with an error code, and contain no stack traces. | Essential |
| AC-NFR-09 | Log entries include a request ID. Extraction, matching and ingestion log their outcome, duration and any failure reason. | Essential |
| AC-NFR-10 | Timestamps are stored in UTC and displayed in IST. | Essential |
| AC-NFR-11 | Schema inspection confirms PostgreSQL as the store, the foreign keys and unique constraints in NFR-DB-02, and indexes on the search and filter fields. | Essential |
| AC-NFR-12 | Every Essential screen is usable at a 360 px-wide viewport (a common small Android width) and at a desktop width, and all UI text is in English. | Essential |
| AC-NFR-13 | The AI-processing disclosure is shown before a candidate's first upload. | Essential |
| AC-NFR-14 | Automated tests for the NFR-MNT-04 areas exist and pass. | Essential |
| AC-NFR-15 | Code review confirms the module boundaries (NFR-MNT-01), the adapter interfaces (NFR-MNT-02), and that weights, thresholds and templates are configuration (NFR-MNT-03). | Essential |
| AC-NFR-16 | Malformed request payloads are rejected with validation errors, and code review finds no SQL built by string concatenation. | Essential |
| AC-NFR-17 | A simulated timeout of the extraction or embedding service marks the affected resume or run `failed` with a user-facing message, and the service keeps running. | Essential |
| AC-NFR-18 | All list endpoints accept pagination parameters and return bounded pages. | Essential |
| AC-NFR-19 | Resume files are encrypted at rest. | Deferrable |
| AC-NFR-20 | A test malware signature file (for example EICAR) is rejected. | Deferrable |
| AC-NFR-21 | Per-user limits on uploads and manual runs are enforced. | Deferrable |
| AC-NFR-22 | Backups run on schedule, a restore has been tested, and the backup retention period is documented. | Deferrable |
| AC-NFR-23 | A machine-readable API specification exists and matches the implementation. | Deferrable |
| AC-NFR-24 | A WCAG 2.1 AA audit of the MVP screens reports no blocking issues. | Deferrable |
| AC-NFR-25 | Status changes are announced by a screen reader. | Deferrable |

### 12.14 Evaluation (`AC-EV`)

| ID | Criterion | Tier |
|---|---|---|
| AC-EV-01 | An evaluation report exists. It compares EV-SYS-01 to EV-SYS-03 on P@K, R@K and NDCG@K, and references the dataset version, Algorithm Version and Model Version. | Essential |
| AC-EV-02 | The report includes the limitations listed in EV-DATA-11. | Essential |
| AC-EV-03 | The automated explanation checks (EV-EXP-01 to EV-EXP-03) pass. | Essential |
| AC-EV-04 | Extraction precision and recall per field are reported (EV-EXT-01). | Essential |
| AC-EV-05 | No UI text or project document claims a performance level or improvement that the report does not support. Category thresholds are labelled uncalibrated until EV-CAL-02 is done. | Essential |

### 12.15 Release Gates (`AC-REL`)

| ID | Criterion | Tier |
|---|---|---|
| AC-REL-01 | The DPDP Act 2023 review (NFR-PRIV-06, OD-28) is complete, and any resulting changes are implemented. | Release gate |
| AC-REL-02 | A production provider has been selected through OD-02, and its Source Terms Record is complete, including storage permissions, attribution, rate limits and retention obligations (NFR-RET-05). | Release gate (production ingestion) |

---

## 13. Decisions Register

### 13.1 Resolved by the Product Owner (v0.2)

| ID | Decision | Resolution | Reflected in |
|---|---|---|---|
| OD-01 | Resume versioning granularity | A Resume Version = Original Resume File + Profile Revision. Every run references both. | D-28, FR-MAT-10, FR-HIS-01 |
| OD-06 | Profile model | A separate Structured Profile for each resume. | D-29, FR-PROF-03 |
| OD-07 | Default fallback on deletion | The candidate must select another default. | D-30, FR-RES-14 |
| OD-11 | OCR | Deferred. Scanned/image-only PDFs receive a clear unsupported-file message. | D-31, FR-EXT-08, FR-EXT-13 |
| OD-15 | Remote roles | Remote roles explicitly open to candidates in India are included. | D-32, FR-ING-07, FR-BRW-05 |
| OD-20 | Unaccepted inferred skills | Excluded from match scores. | D-33, FR-MAT-05, FR-REV-04 |
| OD-25 | Explanation method | Deterministic, template-based explanations grounded in evidence. | D-34, FR-EXP-07, FR-EXP-08 |

### 13.2 Resolved by v0.2 Scope or Consistency Review — Pending Confirmation

These resolutions follow from the 17-day scope reassessment or from requirements already decided. **Please confirm or overturn them.**

| ID | Decision | Resolution | Rationale |
|---|---|---|---|
| OD-03 | Sign-in methods | Email and password only in the MVP. Social/SSO is Future (FR-AUTH-10). | Scope. |
| OD-04 | Email verification and password reset | Verification is Future (FR-AUTH-08). Password reset is Deferrable (FR-AUTH-09). | Scope; both need an email-sending service. |
| OD-05 | Email change | Not in the MVP. Future (FR-PROF-06). | Scope. |
| OD-21 | Confirming an unedited revision | Always create a new run. Never relabel an existing run. | Required by run immutability (FR-HIS-03, NFR-DB-05). |
| OD-22 | Automatic re-matching | Not in the MVP (FR-MAT-13). Future (FR-MAT-15). | Scope and cost. |
| OD-27 | Operator role | Command-line operator command only in the MVP (FR-ING-03). Web UI is Future (FR-ING-18). | Scope. |
| OD-31 | UI languages | English only in the MVP (NFR-UX-05). | Scope. |

### 13.3 Open — Must Be Resolved Before the Dependent Essential Work

| ID | Open Decision | Considerations | Blocks |
|---|---|---|---|
| **OD-02** | **External job API provider selection** | Evaluate: coverage of Indian entry-level technical jobs (including India-eligible remote roles); pricing; rate limits and quotas; attribution; storage and embedding permissions; retention/refresh obligations; reliability; fields provided (skills, experience level, expiry date, remote eligibility). No provider is assumed. The outcome is recorded as a Source Terms Record. | FR-ING-02 (production), AC-REL-02, M-06 |
| **OD-08** | **Match history when a resume is deleted** | (a) Delete the associated runs. (b) Keep runs but remove the profile content and keep only metadata. (c) Block deletion while runs exist. This conflicts with D-27 (history retains the resume version) and with D-12 (candidates can delete resumes). (a) is the simplest and most privacy-preserving option, at the cost of losing that history. | FR-RES-15, FR-HIS, journey 7.10 |
| **OD-10** | **Skill taxonomy** | An existing public taxonomy, a curated internal alias list covering the seven categories, or both. | FR-EXT-06, FR-ING-10, FR-MAT-03 |
| **OD-12** | **Extraction method and provider** | Rule-based, a large language model (hosted or self-hosted), or a hybrid. Affects privacy disclosure, cost and accuracy. | FR-EXT-04–05, FR-EXT-12, NFR-PRIV-05 |
| **OD-13** | **Freshness window and listing age threshold** (and schedule frequency, once FR-ING-16 is built) | Depends on provider terms. A placeholder threshold may be used with sample data. | FR-ING-11, M-06 |
| **OD-16** | **Job retention vs provider terms** | How saved jobs and history are displayed if a provider requires deletion (for example, keeping only minimal metadata). | FR-CAT-06, FR-SAV-05, NFR-RET-05 |
| **OD-17** | **Experience level and employment type taxonomies** | Allowed values, mapping rules from provider fields, and the handling of listings with no experience level. | FR-BRW-06–07, FR-ING-07 |
| **OD-19** | **Embedding model** | Hosted vs self-hosted. Trade-offs: quality, cost, latency, privacy and data residency. | FR-MAT-01, NFR-PRIV-05 |
| **OD-23** | **Category labels and number of categories** | For example "Strong / Good / Partial match". The initial thresholds are uncalibrated (EV-CAL-05). | FR-REC-04 |
| **OD-28** | **Legal/compliance review** | DPDP Act 2023, consent notice, privacy policy and terms of use. Release gate. | NFR-PRIV-06, AC-REL-01 |
| **OD-29** (storage part) | **File storage location** | Local disk vs object storage. | NFR-FILE-04, NFR-PRIV-04 |
| **OD-32** | **Source of evaluation resumes** | Synthetic resumes, consented real resumes, or a mix. | EV-DATA-02 |
| **OD-33** *(new)* | **Jobs that do not distinguish required from preferred skills** | Treat all skills as required, treat all as preferred, or classify them using description cues. | FR-ING-10, FR-MAT-03, FR-GAP-01–02 |

### 13.4 Open — Deferred (Not Needed for the MVP)

| ID | Open Decision | Needed when |
|---|---|---|
| OD-09 | Maximum resumes per candidate | FR-RES-16 is built |
| OD-14 | Cross-source deduplication rule | A second source is integrated (FR-ING-17) |
| OD-18 | Match scores in browse results | FR-BRW-12 is built |
| OD-24 | Recommendation cut-off and list length | FR-REC-08 is built |
| OD-26 | Definition of "weaker skill" | FR-GAP-03 is built |
| OD-29 (encryption and malware part) | Encryption mechanism and scanning tool | NFR-PRIV-07 and NFR-FILE-07 are built |
| OD-30 | Backup retention period | NFR-DB-07 and NFR-RET-03 are built |

### 13.5 Values to Set Before Implementation

| Value | Used by | Status |
|---|---|---|
| Maximum upload size | NFR-FILE-02, FR-RES-03 | TBD; set from typical resume sizes |
| Password policy (minimum length, rules) | FR-AUTH-03 | TBD; follow NIST SP 800-63B |
| Session/token expiry | NFR-SEC-04 | TBD |
| Login/registration rate limit | NFR-SEC-05 | TBD |
| Ingestion retry count and backoff | NFR-API-02 | TBD |
| Listing age threshold | FR-ING-11 | TBD (OD-13); placeholder allowed for sample data |
| Score scale | FR-REC-03 | Proposed 0–100 |
| Initial category thresholds | FR-REC-04 | TBD, documented as uncalibrated (EV-CAL-05) |
| Required vs preferred skill weights; semantic vs skill weights | FR-MAT-03, FR-MAT-04 | TBD, tuned on EV-DATA-08 |
| K values; relevance cut-off | EV-MET-01–03 | Proposed K = 5 and 10; label ≥ 2 |
| Evaluation dataset size | EV-DATA-07 | Proposed 10–20 resumes, pooled top 10 per system |

---

## 14. Assumptions, Dependencies and Risks

### 14.1 Assumptions

| ID | Assumption |
|---|---|
| A-01 | The MVP is a web application. No mobile app was specified. |
| A-02 | Resumes and job listings for the target market are predominantly in English. |
| A-03 | At least one external job API with adequate Indian entry-level technical coverage, and terms that permit SkillBridge's use, exists and can be selected through OD-02. |
| A-04 | Pre-trained embedding and extraction models give useful quality without fine-tuning (EX-09). Section 9 will test this. |
| A-05 | The MVP is built by one developer within a 17-day window. |
| A-06 | Until a provider is selected, a sample dataset is enough to build and test every Essential requirement except production ingestion. |

### 14.2 Dependencies

| ID | Dependency |
|---|---|
| DEP-01 | Provider selection and Source Terms Record (OD-02), before production ingestion. |
| DEP-02 | Embedding model and extraction method (OD-12, OD-19), before extraction and matching are implemented. |
| DEP-03 | Skill taxonomy (OD-10), before skill normalization and skill matching are implemented. |
| DEP-04 | The labelled dataset (EV-DATA), before weights are tuned and before calibration. |

### 14.3 Risks

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-01 | No provider offers adequate Indian entry-level coverage on acceptable terms. | The core value proposition is blocked in production. | Evaluate providers early (OD-02). The adapter design (FR-ING-01) allows combining several sources. |
| R-02 | Provider terms prohibit storing descriptions or embeddings. | Matching design must change. | Per-source permissions (FR-ING-09). Confirm terms before the design is finalized. |
| R-03 | Extraction errors produce inaccurate profiles. | Poor matches and loss of trust. | Mandatory review (FR-REV); provisional labelling (FR-REC-06); extraction evaluation (EV-EXT). |
| R-04 | Users interpret scores as hiring chances. | Misleading guidance. | FR-REC-05, NFR-UX-06, AC-MAT-06. |
| R-05 | Explanations contain unsupported claims. | Loss of trust. | Template-based explanations (FR-EXP-07); automated traceability checks (EV-EXP-01). |
| R-06 | Third-party AI processing of resumes creates privacy or compliance exposure. | Legal and reputational risk. | Disclosure (NFR-PRIV-05); data minimization (FR-EXT-12); legal review (OD-28). |
| R-07 | Matching cost or latency grows with catalogue size. | Slow or expensive runs. | Reuse job embeddings (NFR-PERF-07); measure durations (NFR-PERF-04). |
| R-08 | The Essential scope still exceeds the 17-day window. | The MVP is incomplete. | Build Essential requirements module by module, in journey order. Start no Deferrable work until all Essential criteria pass. Revisit scope if it slips. |
| R-09 | The small, single-annotator evaluation dataset limits what conclusions can be drawn. | Over-interpreting results. | Report results as exploratory where appropriate (EV-DATA-08); mandatory limitations section (EV-DATA-11); expand later (EV-DATA-10). |
| R-10 | Open decisions OD-02, OD-08, OD-10, OD-12, OD-17, OD-19, OD-23 and OD-33 block Essential work. | Implementation stalls. | Resolve them first. Most can be settled by a short investigation, without code. |

---

## Appendix A — Module Traceability

| MVP Module (Brief §3) | Functional Requirements | Journeys | Acceptance Criteria |
|---|---|---|---|
| 1. Registration and login | FR-AUTH-01–10 | 7.1 | AC-AUTH-01–10 |
| 2. Candidate profile management | FR-PROF-01–06 | 7.1, 7.3 | AC-PROF-01–03, AC-NFR-03 |
| 3. Resume upload and management | FR-RES-01–16 | 7.2, 7.5, 7.10 | AC-RES-01–14 |
| 4. Resume parsing and extraction | FR-EXT-01–13 | 7.2 | AC-EXT-01–12 |
| 5. Profile review and correction | FR-REV-01–11 | 7.3 | AC-REV-01–09 |
| 6. External job API ingestion | FR-ING-01–18 | — (operator) | AC-ING-01–17, AC-REL-02 |
| 7. Internal job catalogue | FR-CAT-01–07 | 7.6 | AC-CAT-01–06 |
| 8. Browsing, searching, filtering | FR-BRW-01–12 | 7.6 | AC-BRW-01–08 |
| 9. Semantic and skill-based matching | FR-MAT-01–15 | 7.4, 7.5 | AC-MAT-01–04, 07–12, 16 |
| 10. Ranked recommendations | FR-REC-01–09 | 7.4, 7.5 | AC-MAT-05–06, 13–15, 17–18 |
| 11. Explainable results | FR-EXP-01–08 | 7.7 | AC-EXP-01–03, 05–08 |
| 12. Skill gap analysis | FR-GAP-01–05 | 7.7 | AC-EXP-01, 04, 05, 09 |
| 13. Saved jobs | FR-SAV-01–07 | 7.8 | AC-SAV-01–06 |
| 14. Match history | FR-HIS-01–06 | 7.9 | AC-HIS-01–06 |
| AI evaluation | EV-* | — | AC-EV-01–05 |

---

## Appendix B — Retired Requirement IDs

| Retired ID | Merged into | Reason |
|---|---|---|
| FR-REV-06 | FR-RES-07 | Duplicate: original file immutability under profile editing. |
| FR-ING-13 | NFR-API-01 | Duplicate: provider rate limits. |
| NFR-SEC-03 | FR-AUTH-03 | Duplicate: password policy. |
| NFR-RET-01 | FR-RES-15 | Duplicate: resume deletion scope. |

---

*End of document.*
