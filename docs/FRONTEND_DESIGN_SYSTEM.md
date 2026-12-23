# SkillBridge — Frontend Design System

| Field | Value |
|---|---|
| Version | 0.3 (Draft) |
| Status | v2 visual system **decided**: Warm Minimalism (Section 16). Revisable on review. |
| Last updated | 2026-12-23 |
| Related | [PRD.md](PRD.md) · [CLAUDE.md](../CLAUDE.md) (FRONTEND DESIGN STANDARDS) · [frontend/src/styles/tokens.css](../frontend/src/styles/tokens.css) |
| Visual reference | [SkillBridge design system](https://claude.ai/artifact/5WKSvH3fB3VZRafCDJoqAd): live previews of the tokens and signature components. Private to its owner until shared; this document wins if the two disagree. |

**How to use this document.** Read Sections 1–3 before any frontend task. Build every screen from the tokens (Section 5), the components (Section 9) and the matching page blueprint (Section 10). Run the review checklist (Section 15) before calling any frontend task finished.

---

## 0. Current State

| Item | State |
|---|---|
| Frontend code | Vite + React app in `frontend/`: authentication (sign in, register, session restore, sign out) and a signed-in account page. Resumes, profile review and matches are not built yet. |
| Design tokens | [frontend/src/styles/tokens.css](../frontend/src/styles/tokens.css) is the only copy (the old docs copy was removed). |
| Previous app | A previous, unrelated app is preserved on git branch `backup/old-app`. It is **not** a basis for this design. |
| Stack | React + Vite + JavaScript, plain CSS with CSS Modules (no Tailwind). |

---

## 1. Design Concept — Warm Minimalism, built like a ledger

SkillBridge answers three questions for an early-career candidate: *Which jobs fit me? Why? What am I missing?* The answers are evidence and comparisons, not inspiration. The visual identity is **Warm Minimalism**: a warm neutral page, near-black ink, one restrained clay accent, strong typography and purposeful whitespace. Its structure is a **well-kept ledger**: ruled rows, aligned figures, clear headings, and marginal notes that cite their source. It should feel like a precise instrument a student trusts, not a marketing page that tries to impress them.

### 1.1 Signature elements (what makes it ours)

These six elements give SkillBridge a recognizable identity. Use them consistently, and do not dilute them with generic patterns.

| # | Element | Description | Why |
|---|---|---|---|
| S1 | **Paper and ink** | A warm off-white page (`--color-bg`), near-black ink text, and **ink-coloured primary buttons**. No colour fills for primary actions. | Calm, editorial and distinct from the blue/purple SaaS default. |
| S2 | **One relevance colour** | Clay (`--color-accent`, `#A34E3B`) is reserved for relevance, selection, links and focus. It is never decorative. | Colour carries meaning, so it stays trustworthy. |
| S3 | **Ruled lists, not card grids** | Jobs, resumes, runs and saved jobs are rows separated by hairline rules. Cards are used only for a selected or detail object. | Scannable and dense; avoids "rounded cards everywhere". |
| S4 | **Segmented relevance meter** | The score is a tabular numeral, plus a short meter of N equal segments filled in one colour, plus a text category. No gauges, rings or percent-chance framing. | Honest (PRD FR-REC-05). Readable without colour. |
| S5 | **Evidence by line style** | Skill chips encode evidence type with border style plus a text label: **solid** = Explicit, **dashed** = Inferred, **dashed clay** = Inferred – Accepted, **dotted** = Candidate-added. | A product-specific visual language for D-24; works in greyscale. |
| S6 | **Marginal notes in mono** | Versions, file hashes, run IDs, timestamps and source attribution are set small in Geist Mono and muted, like notes in a ledger's margin. | Makes reproducibility visible without clutter. |

### 1.2 What we explicitly avoid

The CLAUDE.md "Do not use" list applies in full. Concretely, for this product:

- No hero gradient, no illustrated "AI brain", no sparkle icon to signal AI.
- No stat-tile dashboard ("12 matches · 3 saved · 87% avg") as a home page. The candidate's home is their ranked recommendations.
- No circular score gauges, progress rings or "% chance" displays.
- No red–amber–green for match quality. A low match is not an error.
- No glow, glass, neon, floating shapes, gradient borders or animated backgrounds.

---

## 2. Product-driven Design Requirements

| Surface | PRD requirement | Design response |
|---|---|---|
| Recommendations | Ranked list; score and category (FR-REC-01–04) | Ruled rows (S3), right-aligned tabular score and meter (S4). |
| Score | Not a probability (FR-REC-05) | Help text beside every score: "How closely your profile matches this job's description and skills." |
| Provisional results | Persistent label and review link (FR-REC-06) | Amber **Provisional** banner pinned above the list. It cannot be dismissed. |
| Skill evidence | Four types (FR-REV-02, FR-EXP-03) | Evidence chips (S5); Explicit chips link to the resume source. |
| Skill gaps | Missing required vs missing preferred (FR-GAP-01–02) | An evidence table with separate sections. Neutral tone; no red. |
| Processing | `uploaded` / `processing` / `extracted` / `failed` (FR-EXT-03) | A StatusBadge with icon plus text; failure shows the reason and the next step. |
| Unsupported scans | Clear message (FR-EXT-08) | Inline message with a concrete fix ("Export your resume as a text-based PDF, or upload the DOCX"). |
| Browse | Search plus five filters (FR-BRW) | A filter bar with visible, removable active-filter tokens. On mobile it becomes a filter sheet. |
| History | Resume Version and Algorithm/Model Version (FR-HIS-01) | Marginal notes in mono (S6). |
| Active resume | Recommendations depend on the selected resume (FR-REC-09) | A **resume switcher** permanently in the app shell (Section 6.2). |

---

## 3. Visual Design Principles

1. **Hierarchy order:** size → weight → space → colour. Colour is the last tool.
2. **Containers only when they group something.** Prefer rules, alignment and whitespace. A bordered panel is allowed for a form, a detail pane or a dialog.
3. **One accent.** Clay only (S2). Status colours only for status.
4. **Density by task.** Lists are compact (14 px secondary text, 12 px row padding). Onboarding, empty states and forms breathe.
5. **Left-aligned.** Centre only short, single-line elements such as empty-state headlines on narrow screens.
6. **Figures align.** Scores, counts and dates use tabular numerals and right-align in lists.
7. **Real content first.** Design with realistic data: long job titles, long company names, 0 results, 300 results, a profile with 2 skills or 40 skills.

---

## 4. Typography

### 4.1 Families (decided)

| Role | Family | Weights | Source |
|---|---|---|---|
| UI and reading | **Geist** (variable) | 400, 500, 600 | Self-hosted via `@fontsource-variable/geist` (SIL OFL). |
| Marginal notes and data | **Geist Mono** (variable) | 400 | `@fontsource-variable/geist-mono` (SIL OFL). |

**Rationale:** chosen by the product owner on 2026-12-23 for the Warm Minimalism identity (FD-02, which replaced IBM Plex). Geist is clean and editorial and has a matching mono for figures and IDs. Geist is common on AI-generated sites, so the identity has to come from the palette, ruled layouts, hierarchy and restraint, not from the typeface. Headings at 22 px and above use `--letter-spacing-tight`. Geist has no Devanagari; revisit if Indian-language support is added (PRD OD-31). Fonts use `font-display: swap`; the fallback stack is in the tokens.

### 4.2 Scale and usage

| Token | Size | Use | Weight | Line height |
|---|---|---|---|---|
| `--font-size-800` | 36 px | Public landing headline **only** | 600 | tight |
| `--font-size-700` | 28 px | Onboarding headings; large score on the detail pane | 600 | tight |
| `--font-size-600` | 22 px | Page title (one per page) | 600 | tight |
| `--font-size-500` | 18 px | Section headings; job title in the detail pane | 600 | snug |
| `--font-size-400` | 16 px | Body; job title in list rows; form inputs | 400 / 500 | body |
| `--font-size-300` | 14 px | Secondary text: company, location, meta in rows | 400 | snug |
| `--font-size-200` | 13 px | Chips, table headers, help text, mono notes | 400 / 500 | snug |
| `--font-size-100` | 12 px | Fine print, timestamps | 400 | snug |

### 4.3 Rules

- One `h1` per page, at `--font-size-600`. No display-size headings inside the app.
- Sentence case everywhere. Uppercase only for tiny section labels (`--font-size-100`, `--letter-spacing-caps`, weight 500).
- Use `font-variant-numeric: tabular-nums` on scores, counts, dates and pagination.
- Prose (explanations, help, onboarding) is capped at `--prose-max` (about 70 characters).
- Do not use weight 700 or above. Do not use italic for emphasis in UI; use weight 500.

---

## 5. Colour System and Design Tokens

All values are in [tokens.css](../frontend/src/styles/tokens.css). Components use **semantic tokens only**.

### 5.1 Palette (decided)

| Semantic token | Value | Use |
|---|---|---|
| `--color-bg` | `#FAF9F6` warm white | Page background |
| `--color-surface` | `#FFFFFF` | Rows, panels, inputs |
| `--color-surface-sunken` | `#E9E6DF` | Secondary surfaces: filter bar, table headers, info banners |
| `--color-text` | `#171717` ink | Primary text |
| `--color-text-muted` | `#6B665E` | Secondary text (body sizes). Darker than the brief's `#858078`, which fails 4.5:1 |
| `--color-text-subtle` | `#858078` | Non-essential meta, **large or 13 px+ only** (3.7:1) |
| `--color-border` | `#D8D5CE` | Hairline row rules and panel edges (decorative, 1.4:1) |
| `--color-border-strong` | `#8F897F` | Input and control boundaries |
| `--color-primary` / `--color-primary-hover` | `#171717` / `#33312D` | Primary buttons and their hover |
| `--color-accent` | `#A34E3B` clay | Links, selection, focus, relevance meter |
| `--color-accent-strong` | `#843D2D` | Accent hover/pressed |
| `--color-accent-subtle` | `#F5EAE5` | Selected row background; text selection |
| `--color-success-*` | `#E6EFE4` / `#2F5D3A` | Success messages (moss; a status colour, not an accent) |
| `--color-provisional-*` | `#FBF3DE` / `#5B4300` | Provisional banner |
| `--color-warning-*` | `#FAF0D9` / `#7A4F00` | Warnings |
| `--color-danger-*` | `#FAE8E6` / `#9B2C24` | Errors and destructive actions **only** |

### 5.2 Verified contrast (WCAG 2.1 AA)

| Pair | Ratio | Requirement |
|---|---|---|
| Ink on page / on white / on secondary surface | 17.0 / 17.9 / 14.4 : 1 | ≥ 4.5 ✓ |
| Muted text on page / on white | 5.4 / 5.7 : 1 | ≥ 4.5 ✓ |
| Subtle text on page / on white | 3.7 / 3.9 : 1 | ≥ 3 (large/non-essential only) ✓ |
| Accent text on page / on white | 5.4 / 5.7 : 1 | ≥ 4.5 ✓ |
| White on accent / on accent-strong | 5.7 / 7.8 : 1 | ≥ 4.5 ✓ |
| White on ink button / on ink hover | 17.9 / 13.0 : 1 | ≥ 4.5 ✓ |
| Strong border on page / on white | 3.3 / 3.5 : 1 | ≥ 3 (UI components) ✓ |
| Focus ring on page | 5.4 : 1 | ≥ 3 ✓ |
| Warning, danger, success, provisional text on their backgrounds | 6.3, 6.4, 6.5, 8.4 : 1 | ≥ 4.5 ✓ |
| Score fill on track | 3.9 : 1 | ≥ 3 ✓ |

**Clay and danger red are close in hue** (`#A34E3B` and `#9B2C24`). Errors therefore always carry an icon, a hidden "Error:" label and a tinted background, and links are always underlined. Before the matches page is built, check that a clay relevance meter does not read as "bad match"; the meter may need ink instead.

A mid-tone score fill was rejected because it failed 3:1. The meter therefore uses **one fill colour** and shows the level by segment count.

### 5.3 Rules

- No gradients. No colour used purely as decoration.
- Clay never appears on more than one large area per screen (for example the selected row). Everything else uses it as text, lines or small fills.
- Danger red appears only for errors and destructive actions, never for low scores or missing skills.
- **Light mode only in the MVP** (FD-04). Semantic tokens keep dark mode possible later.

### 5.4 Shape, depth and layers

| Token | Value | Use |
|---|---|---|
| `--radius-sm` | 3 px | Buttons, inputs, chips, badges |
| `--radius-md` | 6 px | Panels, dialogs, detail pane |
| — | 0 | List rows (rows are ruled, not boxed) |
| `--shadow-overlay` | soft, 2-layer | Menus, popovers and dialogs **only**. Nothing at rest has a shadow. |

Do not use pill shapes (fully rounded) except for the 8 px status dot.

---

## 6. Spacing and Layout

### 6.1 Spacing

Use a 4 px base and only the `--space-*` tokens. Typical rhythm:

| Context | Value |
|---|---|
| Inside a chip / badge | `--space-1` vertical, `--space-2` horizontal |
| List row padding | `--space-3` vertical, `--space-4` horizontal |
| Between form fields | `--space-5` |
| Between page sections | `--space-10` |
| Page gutter | `--space-4` (mobile) → `--space-8` (≥ 1024 px) |

### 6.2 App shell (decided)

```
≥ 1024px                                        < 1024px
┌────────────┬─────────────────────────────┐    ┌──────────────────────────┐
│ SkillBridge│  Page title          action │    │ ☰  SkillBridge   [resume▾]│
│            │─────────────────────────────│    ├──────────────────────────┤
│ Resume ▾   │                             │    │ Page title               │
│ "SDE — v3" │   content (max 1200px)      │    │                          │
│ ─────────  │                             │    │ content                  │
│ Matches    │                             │    │                          │
│ Browse     │                             │    │                          │
│ Saved      │                             │    │                          │
│ History    │                             │    │                          │
│ Resumes    │                             │    │                          │
│ ─────────  │                             │    │                          │
│ Account    │                             │    │                          │
└────────────┴─────────────────────────────┘    └──────────────────────────┘
```

- **Sidebar** (`--sidebar-width`) on wide screens, with a plain text wordmark, then the **active resume switcher**, then the navigation. Below 1024 px it becomes a top bar with a menu button and a compact resume switcher.
- The active resume switcher shows the resume name, the confirmation state and the default marker. Changing it changes what Matches shows (FR-REC-09).
- The navigation item labels are exactly: **Matches, Browse, Saved, History, Resumes, Account**.

### 6.3 List and detail

At ≥ 1024 px, Matches, Browse and Saved use a **list + detail split**: the list on the left (minimum 420 px) and the detail pane on the right (`--detail-pane-min`). Selecting a row updates the pane and the URL. Below 1024 px, selecting a row opens a full detail page with a back link.

### 6.4 Breakpoints

| Name | Min width | Changes |
|---|---|---|
| base | 360 px | Single column; top bar; filter sheet |
| sm | 480 px | Wider chips row; inline row meta |
| md | 768 px | Two-column forms; inline filter bar |
| lg | 1024 px | Sidebar; list + detail split |
| xl | 1280 px | More gutter; no further layout change |

Touch targets are at least `--tap-target` (44 px) on touch layouts.

---

## 7. Iconography (decided)

| Item | Decision |
|---|---|
| Library | **Phosphor Icons** (`@phosphor-icons/react`, MIT), **Regular** weight only. Dependency to add when scaffolding. |
| Sizes | 16 px inline with 13–14 px text; 20 px in buttons and navigation. |
| Rule | Icons accompany text labels. Icon-only buttons are allowed only for universal actions (close, menu, more), and always have an `aria-label`. |
| Rationale | Consistent single weight, tree-shakeable, and less ubiquitous in AI-generated templates than Lucide. |

Icon meanings stay consistent: `CheckCircle` = Explicit/matched, `Question` = Inferred, `PencilSimple` = Candidate-added, `Warning` = warning, `XCircle` = error, `Bookmark`/`BookmarkSimple` (filled) = save/saved, `ArrowSquareOut` = external link.

---

## 8. Motion

| Rule | Detail |
|---|---|
| Purpose | Motion only for cause and effect, continuity or progress. |
| Durations | `--duration-fast` (120 ms) for hover/press; `--duration-base` (200 ms) for panels, sheets and dialogs. |
| Properties | `opacity` and `transform` only. |
| Reduced motion | Tokens collapse to 0 ms under `prefers-reduced-motion: reduce`. Components must not hard-code durations. |
| Allowed | Detail pane cross-fade; dialog and sheet entrance; save-toggle icon swap; skeleton shimmer (disabled under reduced motion); status badge spinner while `processing`. |
| Not allowed | Animated score counters, staggered list entrances on every load, scroll-triggered reveals in the app, parallax, cursor effects, animated backgrounds, text-splitting effects inside the app. |

---

## 9. Core Components

Build these first, as shared components. Pages are composed from them. Every component uses tokens only, is keyboard-operable, and has its own CSS Module.

### 9.1 Button
| Variant | Look | Use |
|---|---|---|
| Primary | Ink fill, white text | One per view: the main action ("Upload resume", "Confirm profile") |
| Secondary | White fill, strong border, ink text | Other actions |
| Quiet | No border, accent text, underline on hover | Inline/tertiary ("View source") |
| Danger | White fill, danger text and border; filled danger in the confirm dialog | Delete |

States: hover (darken via `--color-accent-strong` for quiet, or a 6% ink overlay), focus (2 px `--color-focus` outline, 2 px offset), disabled (muted text, no pointer), loading (inline spinner and the label kept: "Uploading…").

### 9.2 FormField
A label above the control (never a placeholder used as the label), an optional help text below, and an error text below with an icon. The error is linked by `aria-describedby`, and an invalid border uses danger text colour plus the icon.

### 9.3 StatusBadge (resume processing and run status)
`[icon] Label` in 13 px. `processing` uses a small spinner; `extracted` → "Ready"; `failed` → "Couldn't read file"; `queued`/`running` → "Matching…". The text always carries the meaning.

### 9.4 Banner
A full-width inline block with a 3 px left rule, an icon, a title, body text and an optional action. Variants: **provisional** (amber, persistent: "Results are provisional. Your profile hasn't been confirmed yet. **Review profile**"), info, warning, error. Not dismissible when it reflects a state the user must resolve.

### 9.5 SkillChip (signature S5)
| Evidence | Border | Leading icon | Visible label/tooltip |
|---|---|---|---|
| Explicit | 1 px solid ink | `CheckCircle` | "From your resume" (links to the source entry) |
| Inferred | 1 px dashed strong-border | `Question` | "Inferred — not used in scoring until you accept" |
| Inferred – Accepted | 1 px dashed accent | `CheckCircle` (accent) | "Inferred, accepted by you" |
| Candidate-added | 1 px dotted muted | `PencilSimple` | "Added by you" |

Chips are 13 px, `--radius-sm`, with no fill (white surface). In review mode, Inferred chips show **Accept** and **Reject** buttons. Never encode evidence by colour alone.

### 9.6 RelevanceMeter and ScoreDisplay (signature S4)
```
 78   ▮▮▮▯   Good match
```
- The score is a tabular numeral (16 px in rows, 28 px in the detail pane), on a 0–100 scale (PRD FR-REC-03, proposed).
- The meter has **one segment per category** (the number of categories depends on PRD OD-23). The filled segments use `--color-score-fill` and the empty ones `--color-score-track`. Each segment is 12 × 6 px with 2 px gaps.
- The category label is text. Proposed labels (pending PRD OD-23): *Strong match · Good match · Partial match · Low match*.
- An ⓘ help button explains: "How closely your profile matches this job's description and skills. It is not a prediction of being hired."
- While thresholds are uncalibrated (PRD EV-CAL-05), nothing in the UI claims precision ("highly accurate", "AI-verified").

### 9.7 JobRow
```
 1  Backend Developer Intern                              78  ▮▮▮▯ Good match
    Northwind Systems · Pune · Internship · Entry level
    ✓ Python  ✓ FastAPI  ✓ PostgreSQL   · 2 required skills missing     [Save]
```
- The rank number (muted, tabular) is shown only in recommendations, not in browse.
- Title (16 px, 500) → meta line (14 px, muted) → evidence line (up to 3 matched-skill chips, then a missing count) → Save toggle at the end.
- The selected row has an accent-subtle background and a 3 px accent left rule. Hover has a sunken background.
- The whole row is one link target. The Save button is a separate focusable control.

### 9.8 EvidenceTable (match explanation)
A table, not cards. The columns are **Skill · Job needs · Your evidence**. It is grouped into **Required** and **Preferred**, with matched skills first and then missing skills (missing skills show "Not in your profile" in muted text, no red). The Evidence column shows the SkillChip, plus "Project: Inventory API" as a quiet link to the source. The template explanation sentence sits above the table at prose width.

### 9.9 EmptyState
A left-aligned (centred on mobile) block with a 22 px heading, one sentence and one primary action. No illustration. An optional small icon (24 px, muted). Examples are in Section 11.

### 9.10 Skeleton
Grey blocks shaped like the final rows (title bar, meta bar, chip bars). Use them for lists and the detail pane. Inline actions use a spinner instead.

### 9.11 Dialog
Use it for destructive confirmations (delete resume, delete account) and for choosing a new default resume (PRD FR-RES-14). Focus is trapped, Escape closes it, focus returns to the trigger, and the destructive button sits on the right with an explicit verb ("Delete resume").

### 9.12 FilterBar
Search input, then filter controls (Category, Company, Location, Experience, Type), then active filters shown as removable tokens with a "Clear all" link. Below 768 px it becomes a "Filters (3)" button that opens a sheet.

### 9.13 Pagination
"Showing 21–40 of 312" (tabular) with Previous/Next buttons and page numbers on wide screens.

### 9.14 MarginNote (signature S6)
Mono, 12–13 px, muted. For example: `resume v3 · a1f9c2e · algo 2026.12-a · emb m1 · 22 Dec 2026, 14:05 IST`.

---

## 10. Page Blueprints

Each blueprint states the user's question, the layout, the hierarchy (in order of visual weight), the states and the traps to avoid. **The mandatory workflow in CLAUDE.md still applies.** A blueprint is the starting point for the plan, not a substitute for it.

### 10.1 Public entry (sign in / register)
- **Question:** "What is this, and can I trust it with my resume?"
- **Layout:** A single page with two columns on wide screens. Left: the wordmark, a 36 px headline stating the product plainly ("See which tech jobs fit your resume, and why."), three short factual lines (upload → review → ranked matches with evidence), and a privacy line linking to how resumes are processed. Right: the sign-in/register form in a bordered panel. A single column on mobile, with the form first.
- **Avoid:** hero gradients, product screenshots in fake browser frames, testimonials, logo walls, "Trusted by 10,000+ students".

### 10.2 Onboarding (first sign-in)
- **Question:** "What do I do first?"
- **Layout:** A three-step static indicator (1 Upload, 2 Review, 3 See matches). Text, not an animated stepper. Below it, the AI-processing disclosure (PRD NFR-PRIV-05) and the upload panel.
- **States:** uploading → processing (status badge with "You can leave this page; we'll keep working") → ready, which leads to the review screen.

### 10.3 Resumes
- **Question:** "Which resumes do I have, and what state are they in?"
- **Layout:** Page title with an **Upload resume** primary button. A ruled list: name, StatusBadge, Default marker, confirmation state, upload date (mono), and an actions menu (Rename, Set as default, Review profile, Generate matches, Delete).
- **Upload panel:** a bordered drop area stating "PDF or DOCX, up to {limit}". Scanned PDFs get the unsupported message (Section 11).
- **Empty:** "No resumes yet" plus Upload.

### 10.4 Profile review
- **Question:** "Did it read my resume correctly?"
- **Layout:** A document-like single column at prose-plus width, with sections (Skills, Experience, Projects, Education, Certifications), each with an Edit control. At the top, a summary line ("24 skills · 5 inferred need your review") and an **Inferred skills** tray with Accept/Reject per chip. A sticky footer holds **Save** (secondary) and **Confirm profile** (primary).
- **States:** unsaved changes (footer note), validation errors per field, confirmed (success banner plus "Matches will update").
- **Avoid:** dense multi-column forms; hiding inferred skills.

### 10.5 Matches (recommendations) — the home page
- **Question:** "Which jobs fit me best, and why?"
- **Layout:** Title "Matches for *{resume name}*" plus a MarginNote with the run info. The provisional banner when applicable. A list + detail split of JobRows (rank, score, meter, category) on the left and the explanation detail pane (10.6) on the right.
- **States:** loading (skeleton rows); matching in progress (StatusBadge "Matching…" in the header with the previous results dimmed if they exist); no run yet for this resume ("No matches yet for this resume" plus **Generate matches**); run failed (error banner plus Try again); zero results (an explanation that no active jobs are in scope right now).

### 10.6 Match detail (explanation)
- **Question:** "Why does this job match, and what am I missing?"
- **Hierarchy:** job title (18 px) → company/meta → ScoreDisplay (28 px) with help → the template explanation sentence → EvidenceTable → actions (**Apply on source site** ↗ as primary, Save as secondary) → MarginNote with the Resume Version, versions and source attribution.
- **Avoid:** a radar chart of skills, gauges, "You're a great fit!" copy.

### 10.7 Browse
- **Question:** "What jobs exist, regardless of my profile?"
- **Layout:** FilterBar, then a ruled list (no rank, no score unless PRD FR-BRW-12 is built), with list + detail on wide screens. Pagination.
- **Empty:** "No jobs match these filters", plus **Clear filters**.

### 10.8 Saved
- **Question:** "What did I bookmark?"
- **Layout:** A ruled list, newest first. Inactive jobs keep their row with a muted "No longer active" badge, and their Apply link is disabled, with an explanation.
- **Empty:** "Nothing saved yet. Save jobs from Matches or Browse."

### 10.9 History
- **Question:** "What did matching show me before?"
- **Layout:** A ruled list of runs. Each shows the date (tabular), resume name, confirmed/provisional, result count, and a MarginNote with the versions. Opening a run shows a read-only Matches view with the banner "Viewing a past run from {date}".

### 10.10 Account
- **Question:** "Manage my details and data."
- **Layout:** A single column: display name (editable), email (read-only), then a separated **Delete account** section with a danger button and a confirmation dialog that lists what will be deleted.

---

## 11. Content and Voice

**Voice:** plain, specific, calm. Like a helpful senior student, not a hype machine. Use second person ("your resume"), present tense, short sentences, and real numbers.

**Banned phrases (generic AI and SaaS copy):** "Unlock your potential", "Supercharge", "Revolutionize", "Seamless", "Effortless", "Elevate", "Next-gen", "AI-powered magic", "Your dream job awaits", "Land your dream job", "Smart matching that just works", and any emoji in UI copy.

**Do not overclaim:** never "accurate", "guaranteed" or "chance of getting hired". Say "match", "relevance" and "evidence".

| Situation | Copy |
|---|---|
| Score help | "How closely your profile matches this job's description and skills. It is not a prediction of being hired." |
| Provisional banner | "These results are provisional. Your profile hasn't been confirmed yet. **Review profile**" |
| Processing | "Reading your resume… This usually takes a short while. You can leave this page." |
| Unsupported scan | "We couldn't find any text in this file. It looks like a scanned image. Upload a text-based PDF or the DOCX version." |
| No matches yet | "No matches yet for this resume. **Generate matches**" |
| Inferred skill | "We think you know **Git** because your projects mention GitHub workflows. Accept it to use it in matching." |
| Missing skill | "Not in your profile" (never "You lack…") |
| Delete resume | "Delete "SDE resume"? The file and its extracted profile will be removed." |
| Empty saved | "Nothing saved yet. Save jobs from Matches or Browse to find them here." |

**Sample data for development:** use realistic Indian locations (Bengaluru, Pune, Hyderabad, Chennai, Gurugram, Remote (India-eligible)) and **fictional** company names. Do not add fields the PRD does not define, such as salary or stipend.

---

## 12. Accessibility and Responsive Design

Baseline accessibility is **Essential** for the MVP (PRD NFR-UX-02–06). A full WCAG 2.1 AA audit is Deferrable.

- Every Essential journey is completable by keyboard, with the focus ring (2 px `--color-focus`, 2 px offset) visible everywhere. Never remove `outline` without a replacement.
- Use semantic HTML first: `button`, `a`, `nav`, `main`, `table` for the EvidenceTable, and headings in order.
- Every form control has a `<label>`. Errors use `aria-describedby`.
- Evidence types, categories and statuses always have text (signatures S4 and S5).
- Contrast pairs are as verified in Section 5.2. Do not introduce new pairs without checking them.
- External links say "(opens in a new tab)" to screen readers and show the `ArrowSquareOut` icon.
- Respect reduced motion (Section 8).
- Test at 360 px, 768 px and 1280 px.

---

## 13. React Bits — Integration and Usage

### 13.1 Connection (configured)

| Piece | Location |
|---|---|
| Registry | `frontend/components.json` → `"@react-bits": "https://reactbits.dev/r/{name}.json"` |
| MCP server | `.mcp.json` (repo root) → `shadcn` via `cmd /c "cd /d frontend && npx -y shadcn@4.24.1 mcp"`. Tools: `search_items_in_registries`, `view_items_in_registries`, `list_items_in_registries`, `get_item_examples_from_registries`, `get_add_command_for_items`, `get_project_registries`, `get_audit_checklist`. |
| CLI | `npx shadcn@4.24.1 search / view / add @react-bits/<Name>-JS-CSS -c frontend` (use `add` only after the Vite app exists). |

**Why `cd /d frontend`:** the MCP server reads `components.json` from its start directory and ignored `--cwd` in testing. `cmd /c` is required for `npx` on native Windows. Start Claude Code from the repository root. Use the pinned `shadcn@4.24.1`, even though the tool output suggests `@latest`.

### 13.2 Evaluation for SkillBridge (checked 2026-12-22)

| Component (JS-CSS) | Dependencies | Verdict |
|---|---|---|
| FadeContent | `gsap` | **Not for MVP.** A CSS opacity transition achieves the same effect without adding an animation library. |
| AnimatedContent | `gsap` | **Not for MVP.** Scroll reveals are not allowed in the app (Section 8). |
| CountUp | `motion` | **Rejected.** Animated scores add drama to a relevance number (S4, Section 8). |
| Stepper | `@hugeicons/react`, `@hugeicons/core-free-icons` | **Not for MVP.** Onboarding uses a static three-step indicator. It would also add a second icon library. |
| AnimatedList | `@hugeicons/*` | **Rejected.** Spring-in rows on every load are a generic effect. |
| GradualBlur | none | **Rejected.** Decorative blur. |
| ClickSpark, Magnet | none | **Rejected.** Click and cursor gimmicks. |
| Backgrounds, cursor effects, glow/neon components | various | **Rejected** by the design standards. |

**Conclusion:** the MVP adopts **no React Bits components by default**. The product's character comes from typography, layout and the signature elements, not from effects. React Bits stays connected for specific future needs, such as a public landing page after the MVP, where one restrained component might be justified. Any adoption follows the rules in 13.3.

### 13.3 Adoption rules
1. Start from a specific interaction need, not from browsing.
2. `view` the source and its dependencies. Any **new** npm dependency needs approval. Prefer components without dependencies, and prefer plain CSS when the result is equivalent.
3. The component must pass the CLAUDE.md "do not use" list and Section 8 after customization.
4. Restyle it with tokens, add reduced-motion handling, and check keyboard and screen-reader behaviour.
5. Record the component, variant and reason in the task summary.

**License:** MIT + Commons Clause. You may use it in SkillBridge, including commercially, but you may not sell or redistribute the components themselves. Keep the attribution in the copied files.

---

## 14. CSS Architecture (decided)

| Item | Decision |
|---|---|
| Global CSS | `styles/tokens.css` (tokens), `styles/base.css` (reset, element defaults, focus ring, font faces). Imported once in `main.jsx`. |
| Component CSS | **CSS Modules** (`Button.module.css`), which Vite supports natively with no dependency. |
| Naming | Component folders: `components/Button/Button.jsx` + `Button.module.css`. Pages in `pages/`. |
| Values | Only tokens inside modules. No raw hex, px font sizes or ad-hoc spacing (exception: 1 px borders). |
| Path alias | `@/` → `frontend/src` in `vite.config.js` and `jsconfig.json` (matches `components.json`). |
| Not allowed | Tailwind, CSS-in-JS libraries, UI kits (MUI, Chakra, Ant) without approval. |

---

## 15. Anti-generic Review Checklist

Run this before declaring **any** frontend task complete. Every item must be "yes" or explicitly justified in the task summary.

**Identity**
- [ ] Uses only semantic tokens. No raw hex values, px font sizes or ad-hoc spacing.
- [ ] Primary actions are ink buttons. Clay is used only for relevance, selection, links and focus.
- [ ] No gradients, glow, glass, neon, blobs, illustrations or decorative shadows.
- [ ] Lists are ruled rows. Cards appear only for a selected/detail object or a form panel.
- [ ] Scores use S4 (numeral + segmented meter + text label + help). No gauges, rings or "% chance".
- [ ] Evidence chips use S5 line styles plus text labels.
- [ ] Versions, hashes and timestamps use the MarginNote style (S6).

**Hierarchy and typography**
- [ ] One `h1` per page at `--font-size-600`. No display sizes inside the app.
- [ ] Sentence case. Tabular numerals for figures. Prose capped at `--prose-max`.

**States**
- [ ] Loading (skeleton), empty, error and success states exist for every data view.
- [ ] Copy follows Section 11, with no banned phrases and no overclaiming.

**Accessibility and responsiveness**
- [ ] Keyboard-only pass completed; focus ring visible.
- [ ] Labels on all inputs; meaning never conveyed by colour alone.
- [ ] Checked at 360 px, 768 px and 1280 px.
- [ ] Motion uses the duration tokens and respects reduced motion.

**Engineering**
- [ ] No new dependency without a stated reason and approval.
- [ ] Shared components reused. No duplicate one-off variants.
- [ ] Realistic sample data, including long strings and zero or many results.

---

## 16. Decisions Log

| ID | Decision | Status | Rationale |
|---|---|---|---|
| FD-01 | Palette: Warm Minimalism neutrals (`#FAF9F6`, `#171717`, `#858078`, `#D8D5CE`, `#E9E6DF`), ink primary, a single clay accent `#A34E3B`, muted status colours (Section 5) | **Decided v2** (2026-12-23, replaced bridge green) | Product owner's brief. Two adjustments for AA: muted body text `#6B665E` and control borders `#8F897F`. |
| FD-02 | Fonts: Geist + Geist Mono (variable), self-hosted | **Decided v2** (2026-12-23, replaced IBM Plex) | Product owner's choice. No Devanagari: revisit with OD-31. |
| FD-03 | Type scale (8 steps, 12–36 px) and 4 px spacing scale | **Decided v1** | Section 4.2, 6.1. |
| FD-04 | Light mode only in MVP | **Decided v1** | Scope. Semantic tokens allow dark mode later. |
| FD-05 | Radius 3 px / 6 px; borders over shadows; shadows for overlays only | **Decided v1** | Avoids soft-card SaaS look. |
| FD-06 | Icons: Phosphor Regular | **Decided v1** | Section 7. |
| FD-07 | CSS Modules + global tokens/base | **Decided v1** | No dependency; scoped styles. |
| FD-08 | App shell: sidebar ≥ 1024 px with active resume switcher; top bar below | **Decided v1** | The resume context drives the product (FR-REC-09). |
| FD-09 | Score category labels | **Proposed** | "Strong / Good / Partial / Low match"; needs PRD OD-23. |
| FD-10 | `@/` alias → `frontend/src` | **Decided v1** | Set when scaffolding. |
| FD-11 | Logo | **Interim** | Text wordmark "SkillBridge" in Geist 600, ink, until a logo is designed. |
| FD-12 | React Bits: no components adopted for MVP by default | **Decided v1** | Section 13.2. |
| FD-13 | Design concept: Warm Minimalism with the ledger structure and signatures S1–S6 | **Decided v2** | Section 1. |
| FD-14 | Auth token in `sessionStorage`, Bearer header, no cookies | **Decided** (2026-12-23) | Survives reload, cleared with the tab, no CSRF exposure. HttpOnly cookies would need backend changes; revisit before production. |
| FD-15 | Routing: `react-router`; tests: Vitest + Testing Library + jsdom | **Decided** (2026-12-23) | Protected routes; component tests without a browser. |

Approved dependencies: runtime `react`, `react-dom`, `react-router`, `@phosphor-icons/react`, `@fontsource-variable/geist`, `@fontsource-variable/geist-mono`; development `vite`, `@vitejs/plugin-react`, `vitest`, `@testing-library/react`, `jsdom`. All are pinned to exact versions in `frontend/package.json`.
