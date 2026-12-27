# SkillBridge frontend design system

Draft 0.3, last updated 23 December 2026. Product requirements are in [PRD.md](PRD.md); the colour, type and spacing values themselves live in [frontend/src/styles/tokens.css](../frontend/src/styles/tokens.css).

This is the reference for how SkillBridge looks and behaves. Read sections 1 to 3 before building a screen, build it from the tokens (section 5), the components (section 9) and the page blueprint (section 10), and go through the checklist in section 15 before calling it finished. Other project files refer to these section numbers, so keep them stable.

## 0. Where things stand

The Vite + React app in `frontend/` has authentication so far: sign in, register, session restore, sign out, and a signed-in account page. Resumes, profile review and matches are designed below but not built yet.

`tokens.css` is the only copy of the design tokens. It uses plain CSS with CSS Modules, no Tailwind. An older, unrelated app is kept on the git branch `backup/old-app`; nothing here is based on it.

## 1. The idea: warm minimalism, laid out like a ledger

A student using SkillBridge wants three answers: which jobs fit me, why, and what am I missing. Those answers are evidence and comparisons, so the interface should feel like a careful record rather than a pitch. The look is a warm off-white page, near-black ink, a single clay accent, and typography and spacing doing most of the work. The structure borrows from a well-kept ledger: ruled rows, figures that line up, plain headings, and small notes in the margin saying where a number came from.

### 1.1 Signature elements

Six things make SkillBridge recognisable. They are numbered because other documents refer to them.

**S1, paper and ink.** The page is warm off-white (`--color-bg`) and text is near-black. Primary buttons are ink, not a brand colour. This keeps the product calm and clearly apart from the blue-and-purple SaaS default.

**S2, one relevance colour.** Clay (`--color-accent`, `#A34E3B`) is kept for relevance, selection, links and focus. It is never decoration, which is what lets people trust it to mean something.

**S3, ruled lists instead of card grids.** Jobs, resumes, runs and saved jobs are rows separated by hairlines. A card appears only for a selected or detail object. Rows are denser and easier to scan than a wall of rounded boxes.

**S4, a segmented relevance meter.** A score is shown as a number, a short meter of equal segments in one colour, and a text category such as "Good match". There are no gauges, rings or "% chance" readouts, because the score measures relevance, not the odds of being hired (PRD FR-REC-05). It also reads correctly without colour.

**S5, evidence shown by line style.** Skill chips show where a skill came from through the border plus a text label: solid for Explicit, dashed for Inferred, dashed clay for Inferred – Accepted, dotted for Candidate-added. It works in greyscale and is specific to this product (PRD D-24).

**S6, margin notes in mono.** Versions, file hashes, run IDs, timestamps and source attribution are set small and muted in Geist Mono, like notes in the margin of a ledger. Reproducibility stays visible without cluttering the page.

## 2. What the product asks of the design

Most design decisions trace back to a requirement in the PRD:

| Surface | PRD requirement | How the design answers it |
|---|---|---|
| Recommendations | Ranked list with score and category (FR-REC-01–04) | Ruled rows (S3) with a right-aligned score and meter (S4) |
| Score | Not a probability (FR-REC-05) | Help text next to every score: "How closely your profile matches this job's description and skills." |
| Provisional results | Persistent label and a review link (FR-REC-06) | An amber Provisional banner above the list that can't be dismissed |
| Skill evidence | Four evidence types (FR-REV-02, FR-EXP-03) | Evidence chips (S5); Explicit chips link to where the skill appears in the resume |
| Skill gaps | Missing required vs missing preferred (FR-GAP-01–02) | An evidence table with separate sections, in a neutral tone with no red |
| Processing | `uploaded` / `processing` / `extracted` / `failed` (FR-EXT-03) | A status badge with icon and text; a failure shows the reason and what to do next |
| Scanned PDFs | A clear message (FR-EXT-08) | An inline message with a concrete fix: export a text-based PDF, or upload the DOCX |
| Browse | Search plus five filters (FR-BRW) | A filter bar with active filters shown as removable tokens; a filter sheet on mobile |
| History | Resume version and algorithm/model version (FR-HIS-01) | Margin notes in mono (S6) |
| Active resume | Recommendations depend on the selected resume (FR-REC-09) | A resume switcher that is always visible in the app shell (6.2) |

## 3. Principles

1. Build hierarchy with size first, then weight, then space. Colour comes last.
2. Only draw a container when it groups something. Rules, alignment and whitespace usually do the job; a bordered panel is fine for a form, a detail pane or a dialog.
3. One accent. Clay only (S2), and status colours only for status.
4. Match density to the task. Lists are compact, with 14 px secondary text and 12 px row padding. Onboarding, empty states and forms get more room.
5. Left-align. Centre only short single lines, such as an empty-state heading on a narrow screen.
6. Line figures up. Scores, counts and dates use tabular numerals and sit right-aligned in lists.
7. Design with real content: long job titles, long company names, zero results and three hundred, a profile with two skills and one with forty.

## 4. Typography

### 4.1 Typefaces

The interface uses Geist (variable, weights 400, 500 and 600) for everything you read, and Geist Mono (400) for margin notes and data. Both are self-hosted through `@fontsource-variable/geist` and `@fontsource-variable/geist-mono` under the SIL Open Font License.

Geist was picked on 23 December 2026 to go with the warm minimal look, replacing IBM Plex (FD-02). It is clean, slightly editorial, and has a matching mono for figures and IDs. It is also very common on AI-generated sites, so the identity has to come from the palette, the ruled layouts and the restraint, not from the typeface. Headings at 22 px and up use `--letter-spacing-tight`. Geist has no Devanagari, which matters if Indian-language support is ever added (PRD OD-31). Fonts load with `font-display: swap`, and the fallback stack is in the tokens.

### 4.2 Scale

| Token | Size | Used for | Weight | Line height |
|---|---|---|---|---|
| `--font-size-800` | 36 px | Public landing headline, and nothing else | 600 | tight |
| `--font-size-700` | 28 px | Onboarding headings; the large score in the detail pane | 600 | tight |
| `--font-size-600` | 22 px | Page title, one per page | 600 | tight |
| `--font-size-500` | 18 px | Section headings; job title in the detail pane | 600 | snug |
| `--font-size-400` | 16 px | Body text, job titles in list rows, form inputs | 400 / 500 | body |
| `--font-size-300` | 14 px | Secondary text in rows: company, location, meta | 400 | snug |
| `--font-size-200` | 13 px | Chips, table headers, help text, mono notes | 400 / 500 | snug |
| `--font-size-100` | 12 px | Fine print and timestamps | 400 | snug |

### 4.3 Rules

Each page has one `h1`, at `--font-size-600`; there are no display-size headings inside the app. Use sentence case everywhere. The only uppercase is for tiny section labels, at `--font-size-100` with `--letter-spacing-caps` and weight 500. Scores, counts, dates and pagination get `font-variant-numeric: tabular-nums`. Running text (explanations, help, onboarding) stops at `--prose-max`, about 70 characters. Don't go above weight 600, and don't use italics for emphasis in the UI; use weight 500 instead.

## 5. Colour and tokens

All values are in [tokens.css](../frontend/src/styles/tokens.css). Components only ever use the semantic tokens.

### 5.1 Palette

| Semantic token | Value | Used for |
|---|---|---|
| `--color-bg` | `#FAF9F6` warm white | Page background |
| `--color-surface` | `#FFFFFF` | Rows, panels, inputs |
| `--color-surface-sunken` | `#E9E6DF` | Filter bar, table headers, info banners |
| `--color-text` | `#171717` ink | Primary text |
| `--color-text-muted` | `#6B665E` | Secondary body text. Darker than the brief's `#858078`, which fails 4.5:1 |
| `--color-text-subtle` | `#858078` | Non-essential meta, only at 13 px or larger (3.7:1) |
| `--color-border` | `#D8D5CE` | Hairline row rules and panel edges (decorative, 1.4:1) |
| `--color-border-strong` | `#8F897F` | Input and control outlines |
| `--color-primary` / `--color-primary-hover` | `#171717` / `#33312D` | Primary buttons |
| `--color-accent` | `#A34E3B` clay | Links, selection, focus, the relevance meter |
| `--color-accent-strong` | `#843D2D` | Accent on hover or press |
| `--color-accent-subtle` | `#F5EAE5` | Selected row background; text selection |
| `--color-success-*` | `#E6EFE4` / `#2F5D3A` | Success messages (moss: a status colour, not a second accent) |
| `--color-provisional-*` | `#FBF3DE` / `#5B4300` | The provisional banner |
| `--color-warning-*` | `#FAF0D9` / `#7A4F00` | Warnings |
| `--color-danger-*` | `#FAE8E6` / `#9B2C24` | Errors and destructive actions, nothing else |

### 5.2 Contrast

Checked against WCAG 2.1 AA:

| Pair | Ratio | Needs |
|---|---|---|
| Ink on page / on white / on sunken surface | 17.0 / 17.9 / 14.4 : 1 | 4.5 |
| Muted text on page / on white | 5.4 / 5.7 : 1 | 4.5 |
| Subtle text on page / on white | 3.7 / 3.9 : 1 | 3 (large or non-essential text only) |
| Accent text on page / on white | 5.4 / 5.7 : 1 | 4.5 |
| White on accent / on accent-strong | 5.7 / 7.8 : 1 | 4.5 |
| White on ink button / on ink hover | 17.9 / 13.0 : 1 | 4.5 |
| Strong border on page / on white | 3.3 / 3.5 : 1 | 3 (UI components) |
| Focus ring on page | 5.4 : 1 | 3 |
| Warning, danger, success, provisional text on their backgrounds | 6.3, 6.4, 6.5, 8.4 : 1 | 4.5 |
| Score fill on track | 3.9 : 1 | 3 |

Clay and danger red are close in hue (`#A34E3B` against `#9B2C24`). To keep them apart, errors always carry an icon, a hidden "Error:" label and a tinted background, and links are always underlined. One thing to check before the matches page is built: a clay relevance meter might read as "bad match", in which case it should switch to ink.

A mid-tone score fill was tried and dropped because it failed 3:1, which is why the meter uses one fill colour and shows the level by how many segments are filled.

### 5.3 Rules

No gradients, and no colour used just to decorate. Clay covers at most one large area per screen (the selected row, say); elsewhere it appears as text, lines or small fills. Danger red is for errors and destructive actions only, never for a low score or a missing skill. There is also a dark theme (FD-04). It only gives the semantic tokens different values, so no component knows which theme is on. The idea is paper at night: a warm charcoal page (`#161513`) rather than blue-black, warm off-white text, and the same clay accent lifted to `#DC8A72` so it still reads on dark. Primary buttons stay ink, which on dark means the lightest tone. Every text pair passes AA; the ratios are noted next to each value in `tokens.css`. The site starts with the device's setting, and a switch in each header changes it and remembers the choice in `localStorage`. A small script, `public/theme.js`, sets the theme before the page draws so there's no flash of the wrong one. It's a separate file because the site's Content-Security-Policy doesn't allow inline scripts.

### 5.4 Shape, depth and layers

Buttons, inputs, chips and badges use `--radius-sm` (3 px); panels, dialogs and the detail pane use `--radius-md` (6 px). List rows have no radius at all, since they're ruled rather than boxed. The one pill shape is the 8 px status dot.

`--shadow-overlay`, a soft two-layer shadow, is for menus, popovers and dialogs. Nothing sitting on the page has a shadow.

## 6. Spacing and layout

### 6.1 Spacing

Spacing is on a 4 px base, using only the `--space-*` tokens. The usual rhythm: chips and badges get `--space-1` vertical and `--space-2` horizontal padding, list rows `--space-3` by `--space-4`, form fields sit `--space-5` apart, and page sections `--space-10` apart. The page gutter grows from `--space-4` on phones to `--space-8` from 1024 px.

### 6.2 App shell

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

On wide screens a sidebar (`--sidebar-width`) holds the plain text wordmark, then the active resume switcher, then the navigation. Below 1024 px it collapses into a top bar with a menu button and a compact switcher.

The resume switcher shows the resume's name, whether its profile is confirmed, and whether it's the default. Switching it changes what Matches shows (FR-REC-09). The navigation labels are exactly Matches, Browse, Saved, History, Resumes and Account.

### 6.3 List and detail

From 1024 px, Matches, Browse and Saved split into a list on the left (at least 420 px) and a detail pane on the right (`--detail-pane-min`). Selecting a row updates both the pane and the URL. On narrower screens, selecting a row opens a full detail page with a back link.

### 6.4 Breakpoints

| Name | From | What changes |
|---|---|---|
| base | 360 px | Single column, top bar, filter sheet |
| sm | 480 px | Wider chip row; row meta on one line |
| md | 768 px | Two-column forms; inline filter bar |
| lg | 1024 px | Sidebar; list and detail split |
| xl | 1280 px | More gutter, same layout |

On touch layouts, every target is at least `--tap-target` (44 px).

## 7. Icons

Icons come from Phosphor (`@phosphor-icons/react`, MIT), in the Regular weight only. They're 16 px next to 13–14 px text and 20 px in buttons and navigation. Phosphor was chosen for its single consistent weight, because it tree-shakes well, and because it shows up in AI-generated templates less often than Lucide does.

An icon goes with a text label. Icon-only buttons are fine for the universal actions (close, menu, more) and always get an `aria-label`.

Keep meanings consistent: `CheckCircle` for Explicit or matched, `Question` for Inferred, `PencilSimple` for Candidate-added, `Warning` for a warning, `XCircle` for an error, `Bookmark` and filled `BookmarkSimple` for save and saved, `ArrowSquareOut` for an external link.

## 8. Motion

Motion is there to show cause and effect, continuity or progress, and for nothing else. Hover and press use `--duration-fast` (120 ms); panels, sheets and dialogs use `--duration-base` (200 ms). Only `opacity` and `transform` are animated.

Both duration tokens drop to 0 ms under `prefers-reduced-motion: reduce`, so components must never hard-code a duration.

What's allowed: a cross-fade in the detail pane, dialogs and sheets sliding in, the save icon swapping, a skeleton shimmer (off under reduced motion), and a spinner on the status badge while a resume is processing. What isn't: counting-up scores, staggered list entrances on every load, scroll-triggered reveals, parallax, cursor effects, animated backgrounds, and text-splitting effects.

## 9. Core components

These are shared components, built once and reused; pages are put together from them. Each one uses tokens only, works from the keyboard, and has its own CSS Module.

### 9.1 Button

There are four variants. Primary is an ink fill with white text, used once per view for the main action ("Upload resume", "Confirm profile"). Secondary is white with a strong border and ink text, for everything else. Quiet has no border, accent-coloured text and an underline on hover, for small inline actions like "View source". Danger is white with danger-coloured text and border, filled only inside the confirmation dialog.

On hover, quiet buttons darken to `--color-accent-strong` and the others get a 6% ink overlay. Focus is a 2 px `--color-focus` outline with a 2 px offset. Disabled buttons have muted text and no pointer. While loading, a button shows an inline spinner and keeps its label ("Uploading…").

### 9.2 FormField

The label goes above the control; a placeholder is never the label. Optional help text and the error message sit below, and the error has an icon. The error is tied to the input with `aria-describedby`, and an invalid field shows a danger-coloured border together with the icon.

### 9.3 StatusBadge

Shows resume processing and run status as `[icon] Label` at 13 px. `processing` gets a small spinner, `extracted` reads "Ready", `failed` reads "Couldn't read file", and a run in progress reads "Matching…". The text always carries the meaning, so the icon is a hint, not the message.

### 9.4 Banner

A full-width inline block with a 3 px rule on the left, an icon, a title, body text and an optional action. It comes in provisional, info, warning and error variants. The provisional one is amber and stays put: "Results are provisional. Your profile hasn't been confirmed yet. Review profile". A banner can't be dismissed while it describes something the user still has to deal with.

### 9.5 SkillChip (S5)

| Evidence | Border | Icon | Label or tooltip |
|---|---|---|---|
| Explicit | 1 px solid ink | `CheckCircle` | "From your resume" (links to where it appears) |
| Inferred | 1 px dashed strong border | `Question` | "Inferred — not used in scoring until you accept" |
| Inferred – Accepted | 1 px dashed accent | `CheckCircle` in accent | "Inferred, accepted by you" |
| Candidate-added | 1 px dotted muted | `PencilSimple` | "Added by you" |

Chips are 13 px with `--radius-sm` and no fill, sitting on white. In review mode, Inferred chips get Accept and Reject buttons. Evidence type is never shown by colour alone.

### 9.6 RelevanceMeter and ScoreDisplay (S4)

```
 78   ▮▮▮▯   Good match
```

The score is a tabular number on a 0–100 scale (PRD FR-REC-03, proposed): 16 px in rows, 28 px in the detail pane. The meter has one segment per category; how many categories there are depends on PRD OD-23. Filled segments use `--color-score-fill` and empty ones `--color-score-track`, each 12 × 6 px with 2 px gaps. The category is a text label, provisionally Strong match, Good match, Partial match and Low match, pending OD-23.

An ⓘ button next to the score explains it: "How closely your profile matches this job's description and skills. It is not a prediction of being hired." Until the thresholds are calibrated (PRD EV-CAL-05), nothing in the interface claims precision, so no "highly accurate" and no "AI-verified".

### 9.7 JobRow

```
 1  Backend Developer Intern                              78  ▮▮▮▯ Good match
    Northwind Systems · Pune · Internship · Entry level
    ✓ Python  ✓ FastAPI  ✓ PostgreSQL   · 2 required skills missing     [Save]
```

A row reads top to bottom: title (16 px, weight 500), a muted meta line (14 px), then up to three matched-skill chips with a count of missing ones, and a Save toggle at the end. The muted rank number only appears in recommendations, not in Browse.

The selected row gets the accent-subtle background and a 3 px accent rule on the left; hovering gives the sunken background. The whole row is a single link, and Save is a separate focusable control.

### 9.8 EvidenceTable

The match explanation is a real table, not a set of cards, with the columns Skill, Job needs and Your evidence. It's split into Required and Preferred, matched skills first and missing ones after. A missing skill says "Not in your profile" in muted text, never in red. The evidence column holds the skill chip plus a quiet link to the source, such as "Project: Inventory API". The one-sentence explanation from the template sits above the table at prose width.

### 9.9 EmptyState

A heading at 22 px, one sentence and one primary action, left-aligned (centred on phones). Optionally a small muted icon at 24 px, but no illustration. Examples are in section 11.

### 9.10 Skeleton

Grey blocks in the shape of the real content (a bar for the title, one for the meta, a few for chips), used for lists and the detail pane. Inline actions use a spinner instead.

### 9.11 Dialog

Used for destructive confirmations (delete resume, delete account) and for picking a new default resume (PRD FR-RES-14). Focus is trapped inside, Escape closes it, and focus goes back to whatever opened it. The destructive button sits on the right and names the action ("Delete resume").

### 9.12 FilterBar

A search input, then the five filters (Category, Company, Location, Experience, Type), then the active filters as removable tokens with a "Clear all" link. Below 768 px it shrinks to a "Filters (3)" button that opens a sheet.

### 9.13 Pagination

"Showing 21–40 of 312" in tabular figures, with Previous and Next, plus page numbers on wide screens.

### 9.14 MarginNote (S6)

Mono at 12–13 px, muted. For example: `resume v3 · a1f9c2e · algo 2026.12-a · emb m1 · 22 Dec 2026, 14:05 IST`.

## 10. Page blueprints

Each blueprint gives the question the user brings to the page, the layout, what should carry the most visual weight, the states to design, and the traps to avoid. A blueprint is where the plan for a page starts, not a replacement for it: check the page's journey in the PRD, settle the layout and states before building, then test it at all three widths and run the section 15 checklist.

### 10.1 Sign in and register

The visitor is asking what this is and whether they can trust it with their resume. On wide screens the page has two columns. The left holds the wordmark, a 36 px headline that says plainly what the product does ("See which tech jobs fit your resume, and why."), three short factual lines (upload, review, ranked matches with evidence), and a privacy line linking to how resumes are processed. The right holds the form in a bordered panel. On phones it's one column with the form first.

Leave out hero gradients, screenshots in fake browser frames, testimonials, logo walls and "Trusted by 10,000+ students".

### 10.2 Onboarding

On first sign-in the question is simply what to do first. A static three-step indicator (1 Upload, 2 Review, 3 See matches) sits at the top, as text rather than an animated stepper. Below it comes the note about how resumes are processed by AI (PRD NFR-PRIV-05), then the upload panel. The page moves through uploading, then processing (a status badge with "You can leave this page; we'll keep working"), then ready, which leads into profile review.

### 10.3 Resumes

"Which resumes do I have, and what state are they in?" The page title sits next to an Upload resume button. Below is a ruled list showing each resume's name, status badge, default marker, confirmation state and upload date (in mono), with an actions menu: Rename, Set as default, Review profile, Generate matches, Delete.

The upload panel is a bordered drop area that says "PDF or DOCX, up to {limit}". Scanned PDFs get the unsupported-file message from section 11. With no resumes, the page shows "No resumes yet" and an Upload button.

### 10.4 Profile review

"Did it read my resume correctly?" This is a single column at a little over prose width, laid out like a document, with sections for Skills, Experience, Projects, Education and Certifications, each with its own Edit control. At the top, a summary ("24 skills · 5 inferred need your review") and a tray of inferred skills, each with Accept and Reject. A sticky footer holds Save (secondary) and Confirm profile (primary).

Design for unsaved changes (a note in the footer), validation errors per field, and the confirmed state (a success banner saying matches will update). Avoid dense multi-column forms, and never tuck inferred skills out of sight.

### 10.5 Matches, the home page

"Which jobs fit me best, and why?" The title reads "Matches for {resume name}", with a margin note giving the run details. The provisional banner appears when it applies. Then comes the list and detail split: job rows with rank, score, meter and category on the left, the explanation (10.6) on the right.

The states: skeleton rows while loading; "Matching…" in the header while a run is in progress, with any previous results dimmed; "No matches yet for this resume" with a Generate matches button when there's no run; an error banner with Try again when a run fails; and, for zero results, an explanation that no active jobs are in scope right now.

### 10.6 Match detail

"Why does this job match, and what am I missing?" Top to bottom: the job title (18 px), company and meta, the score display (28 px) with its help button, the explanation sentence, the evidence table, the actions (Apply on source site as primary, Save as secondary), and finally a margin note with the resume version, the algorithm and model versions, and the job's source.

No radar charts of skills, no gauges, no "You're a great fit!".

### 10.7 Browse

"What jobs exist, whatever my profile says?" The filter bar, then a ruled list without rank or score (unless PRD FR-BRW-12 gets built), with list and detail on wide screens, and pagination. If nothing matches: "No jobs match these filters" and a Clear filters button.

### 10.8 Saved

"What did I bookmark?" A ruled list, newest first. A job that's no longer active keeps its row with a muted "No longer active" badge, and its Apply link is disabled with a short explanation. When the list is empty: "Nothing saved yet. Save jobs from Matches or Browse."

### 10.9 History

"What did matching show me before?" A ruled list of past runs, each with its date, the resume used, whether it was confirmed or provisional, the number of results, and a margin note with the versions. Opening a run shows a read-only Matches view under the banner "Viewing a past run from {date}".

### 10.10 Account

For managing your details and data. One column: an editable display name, the email (read-only), and then, set apart, a Delete account section with a danger button and a confirmation dialog that lists exactly what will be deleted.

## 11. Writing for the interface

Write plainly and specifically, in a calm tone, the way a helpful senior student would explain something. Use "you" and "your resume", the present tense, short sentences and real numbers.

Some phrases are generic AI and SaaS copy and don't belong anywhere in the product: "Unlock your potential", "Supercharge", "Revolutionize", "Seamless", "Effortless", "Elevate", "Next-gen", "AI-powered magic", "Your dream job awaits", "Land your dream job", "Smart matching that just works". No emoji in interface text either.

Don't overclaim. The product never says "accurate", "guaranteed" or "chance of getting hired"; it talks about matches, relevance and evidence.

| Situation | Copy |
|---|---|
| Score help | "How closely your profile matches this job's description and skills. It is not a prediction of being hired." |
| Provisional banner | "These results are provisional. Your profile hasn't been confirmed yet. Review profile" |
| Processing | "Reading your resume… This usually takes a short while. You can leave this page." |
| Scanned PDF | "We couldn't find any text in this file. It looks like a scanned image. Upload a text-based PDF or the DOCX version." |
| No matches yet | "No matches yet for this resume. Generate matches" |
| Inferred skill | "We think you know Git because your projects mention GitHub workflows. Accept it to use it in matching." |
| Missing skill | "Not in your profile" (never "You lack…") |
| Delete resume | "Delete "SDE resume"? The file and its extracted profile will be removed." |
| Nothing saved | "Nothing saved yet. Save jobs from Matches or Browse to find them here." |

Sample data for development should use real Indian locations (Bengaluru, Pune, Hyderabad, Chennai, Gurugram, and Remote for roles open to candidates in India) and made-up company names. Don't invent fields the PRD doesn't define, such as salary or stipend.

## 12. Accessibility and responsive design

Baseline accessibility is required for the MVP (PRD NFR-UX-02–06); a full WCAG 2.1 AA audit can come later.

Every essential journey has to work from the keyboard alone, with the focus ring (2 px `--color-focus`, 2 px offset) visible throughout. Never remove `outline` without putting something in its place. Reach for semantic HTML first: `button`, `a`, `nav`, `main`, a real `table` for the evidence table, and headings in order. Every control has a `<label>`, and errors are linked with `aria-describedby`.

Evidence types, categories and statuses always have text (S4, S5). Stick to the contrast pairs checked in 5.2, and check any new pair before using it. External links tell screen readers "(opens in a new tab)" and show the `ArrowSquareOut` icon. Reduced motion is respected as described in section 8. Test every screen at 360, 768 and 1280 px.

## 13. React Bits

### 13.1 How it's connected

React Bits is wired up as a component registry, not installed as a package. `frontend/components.json` points `@react-bits` at `https://reactbits.dev/r/{name}.json`, and `.mcp.json` at the repository root starts the `shadcn` MCP server with `cmd /c "cd /d frontend && npx -y shadcn@4.24.1 mcp"`. From the command line, `npx shadcn@4.24.1 search`, `view` and `add @react-bits/<Name>-JS-CSS -c frontend` do the same jobs.

The `cd /d frontend` is there because the MCP server reads `components.json` from the folder it starts in and ignored `--cwd` when tested; `cmd /c` is needed for `npx` on Windows. Stay on the pinned `shadcn@4.24.1` even though the tool suggests `@latest`.

### 13.2 What was evaluated

Checked on 22 December 2026:

| Component (JS-CSS) | Dependencies | Verdict |
|---|---|---|
| FadeContent | `gsap` | Not for the MVP: a CSS opacity transition does the same without an animation library |
| AnimatedContent | `gsap` | Not for the MVP: scroll reveals aren't allowed in the app (section 8) |
| CountUp | `motion` | Rejected: an animated score turns a relevance number into a show (S4, section 8) |
| Stepper | `@hugeicons/react`, `@hugeicons/core-free-icons` | Not for the MVP: onboarding uses a static indicator, and this would bring a second icon set |
| AnimatedList | `@hugeicons/*` | Rejected: rows springing in on every load is a generic effect |
| GradualBlur | none | Rejected: decorative blur |
| ClickSpark, Magnet | none | Rejected: click and cursor gimmicks |
| Backgrounds, cursor effects, glow and neon components | various | Rejected under the design standards |

So the MVP uses no React Bits components. The character of the product comes from its typography, layout and signature elements, not from effects. The registry stays connected in case a specific need turns up later, a public landing page after the MVP being the likeliest, where one restrained component might earn its place.

Later (26 December 2026), one did: Noise, which has no dependencies. It became `PaperGrain`, a faint grain drawn once to a small tile and laid over the page background so the warm neutrals read as paper rather than flat fill. It doesn't move, it sits behind everything at 4% opacity, and it's hidden in forced-colours mode and in print.

### 13.3 Adopting a component

Start from a specific interaction you need, not from browsing the catalogue. View the component's source and dependencies first; any new npm dependency needs approval, and a dependency-free component or plain CSS wins when the result is the same. After customising, it still has to pass the checklist in section 15 and the motion rules in section 8. Restyle it with tokens, add reduced-motion handling, check it with the keyboard and a screen reader, and note the component, variant and reason in the task summary.

React Bits is licensed MIT plus Commons Clause. SkillBridge can use the components, commercially too, but must not sell or redistribute the components themselves. Keep the attribution in any copied file.

## 14. CSS architecture

Two global stylesheets are imported once in `main.jsx`: `styles/tokens.css` for the tokens and `styles/base.css` for the reset, element defaults, focus ring and font faces. Everything else is a CSS Module next to its component (`components/Button/Button.jsx` with `Button.module.css`), which Vite handles natively. Pages live in `pages/`.

Modules only use tokens: no raw hex values, pixel font sizes or one-off spacing, apart from 1 px borders. The `@/` alias points at `frontend/src` in both `vite.config.js` and `jsconfig.json`, matching `components.json`. Tailwind, CSS-in-JS libraries and UI kits such as MUI, Chakra or Ant need approval before they come anywhere near the project.

## 15. Anti-generic review checklist

Go through this before calling any frontend task finished. Each item should be a yes; where it isn't, say why in the task summary.

Identity:
- [ ] Only semantic tokens are used: no raw hex values, pixel font sizes or one-off spacing.
- [ ] Primary actions are ink buttons, and clay appears only for relevance, selection, links and focus.
- [ ] No gradients, glow, glass, neon, blobs, illustrations or decorative shadows.
- [ ] Lists are ruled rows; cards appear only for a selected or detail object, or a form panel.
- [ ] Scores follow S4 (number, segmented meter, text label, help), with no gauges, rings or "% chance".
- [ ] Evidence chips follow S5: line style plus a text label.
- [ ] Versions, hashes and timestamps are margin notes (S6).

Hierarchy and type:
- [ ] One `h1` per page at `--font-size-600`, and no display sizes inside the app.
- [ ] Sentence case, tabular figures, prose capped at `--prose-max`.

States:
- [ ] Every data view has loading (skeleton), empty, error and success states.
- [ ] Copy follows section 11: none of the banned phrases, no overclaiming.

Accessibility and layout:
- [ ] Tested with the keyboard alone, with the focus ring visible.
- [ ] Every input is labelled, and nothing relies on colour alone.
- [ ] Checked at 360, 768 and 1280 px.
- [ ] Motion uses the duration tokens and respects reduced motion.

Engineering:
- [ ] No new dependency without a stated reason and approval.
- [ ] Shared components are reused rather than copied into one-off variants.
- [ ] Tested with realistic data, including long strings and zero or many results.

## 16. Decisions

| ID | Decision | Status | Why |
|---|---|---|---|
| FD-01 | Warm minimal palette (`#FAF9F6`, `#171717`, `#858078`, `#D8D5CE`, `#E9E6DF`), ink primary buttons, a single clay accent `#A34E3B`, muted status colours (section 5) | Decided 23 Dec 2026, replacing the earlier green palette | The product owner's brief, with two changes to pass AA: muted body text `#6B665E` and control borders `#8F897F` |
| FD-02 | Geist and Geist Mono (variable), self-hosted | Decided 23 Dec 2026, replacing IBM Plex | The product owner's choice. No Devanagari, so revisit with OD-31 |
| FD-03 | An 8-step type scale (12–36 px) and a 4 px spacing scale | Decided | Sections 4.2 and 6.1 |
| FD-04 | Light mode in the MVP, then a dark theme with a switch | Decided 27 Dec 2026, replacing light only | Asked for after the MVP; semantic tokens meant no component had to change (section 5.3) |
| FD-05 | 3 px and 6 px radii; borders rather than shadows; shadows only on overlays | Decided | Keeps away from the soft-card SaaS look |
| FD-06 | Phosphor icons, Regular weight | Decided | Section 7 |
| FD-07 | CSS Modules plus global tokens and base styles | Decided | No dependency, and styles stay scoped |
| FD-08 | Sidebar with the resume switcher from 1024 px, top bar below | Decided | Everything depends on which resume is active (FR-REC-09) |
| FD-09 | Score categories: Strong, Good, Partial, Low match | Proposed | Waiting on PRD OD-23 |
| FD-10 | `@/` alias for `frontend/src` | Decided | Set up with the Vite app |
| FD-11 | Logo | Interim | A text wordmark, "SkillBridge" in Geist 600 in ink, until there's a real logo |
| FD-12 | No React Bits components in the MVP, then Noise as a static paper grain | Decided | Section 13.2 |
| FD-13 | Warm minimalism with the ledger structure and signatures S1–S6 | Decided | Section 1 |
| FD-14 | Auth token in `sessionStorage`, sent as a Bearer header, no cookies | Decided 23 Dec 2026 | Survives a reload, disappears with the tab, and leaves nothing for CSRF to use. HttpOnly cookies would need backend changes; worth revisiting before production |
| FD-15 | `react-router` for routing; Vitest, Testing Library and jsdom for tests | Decided 23 Dec 2026 | Protected routes, and component tests without a browser |

The approved dependencies are `react`, `react-dom`, `react-router`, `@phosphor-icons/react`, `@fontsource-variable/geist` and `@fontsource-variable/geist-mono` at runtime, and `vite`, `@vitejs/plugin-react`, `vitest`, `@testing-library/react` and `jsdom` for development. All of them are pinned to exact versions in `frontend/package.json`.
