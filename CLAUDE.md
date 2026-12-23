# SkillBridge — Instructions for Claude Code

SkillBridge is an AI-powered resume-to-job matching platform for students, fresh graduates and entry-level technical job seekers in India. Product requirements live in [docs/PRD.md](docs/PRD.md). Frontend design guidance lives in [docs/FRONTEND_DESIGN_SYSTEM.md](docs/FRONTEND_DESIGN_SYSTEM.md).

Repository layout: `frontend/` (React + Vite + JavaScript + CSS), `backend/` (Python + FastAPI), `docs/`. PostgreSQL is the database.

---

## FRONTEND DESIGN STANDARDS

These rules apply to **every** frontend task in SkillBridge. Read [docs/FRONTEND_DESIGN_SYSTEM.md](docs/FRONTEND_DESIGN_SYSTEM.md) before any frontend work. If these rules conflict with that document, these rules win.

**The visual system is already decided.** Do not invent new colours, fonts, radii, shadows or spacing. Use:
- the tokens in `frontend/src/styles/tokens.css`;
- the **Warm Minimalism** identity (warm neutrals, ink, one clay accent `#A34E3B`, Geist) and its ledger signature elements S1–S6 (design doc §1);
- the core components (§9) and the page blueprints (§10).

Propose a token change explicitly if one is needed.

### Design philosophy

SkillBridge must look like a real, professionally designed technology product. Every visual choice must be justified by the product and its users, not by what is common in AI-generated websites.

**Do not use:**
- Generic AI-generated SaaS templates or landing-page clichés.
- Purple or blue gradients used as decoration.
- Glowing cards, neon effects, or glow-on-hover.
- Glassmorphism (frosted, translucent panels), except in a rare, justified case.
- Floating blobs, decorative orbs, or abstract "AI" illustrations.
- Rounded cards as the default container for everything.
- Oversized hero headings without a clear typographic hierarchy.
- Animation that does not improve understanding or interaction.
- Generic dashboard layouts (stat tiles plus a chart) that ignore what the page is actually for.

### Design expectations

- Keep one consistent visual identity, built on the shared design tokens.
- Choose typography, spacing, proportions and hierarchy deliberately, using the type and spacing scales.
- Design around the real tasks of students and job seekers: uploading a resume, checking extracted data, comparing jobs, understanding why a job matches, and finding missing skills.
- Make all pages feel like one product. Reuse layouts and components.
- Every data view has designed **empty, loading, error and success** states.
- Prioritize usability, accessibility (keyboard, labels, contrast, not colour alone) and responsive behaviour, from a 360 px-wide viewport upward.
- Use subtle animation only when it aids interaction. Always honour `prefers-reduced-motion`.
- Avoid visual clutter. Whitespace and alignment carry structure, not decoration.

### Product-specific rules (from the PRD)

- Match scores measure relevance. Never present them as a hiring probability, and avoid wording or visuals (gauges, odds, percentages framed as "chance") that imply one.
- Skill evidence types (Explicit, Inferred, Inferred – Accepted, Candidate-added) and score categories must be distinguishable by text or icon, not only by colour.
- Provisional results (unconfirmed profile) always show a persistent label with a link to profile review.

### Component strategy

- **React Bits** (https://reactbits.dev) is a component resource, not a dependency to install wholesale. The MVP adopts **no** React Bits components by default (design doc §13.2). Adopt one only for a specific, justified need.
  - Search and view before building complex animations or effects from scratch: use the `shadcn` MCP server, or `npx shadcn@4.24.1 search @react-bits --query "<term>" -c frontend`.
  - Use only **JS-CSS** variants (`@react-bits/<Name>-JS-CSS`). Never use `-TS-*` or `-TW` variants.
  - Before adding a component: run `npx shadcn@4.24.1 view @react-bits/<Name>-JS-CSS -c frontend`, read its source, list its npm dependencies, and get approval for any **new** dependency.
  - After adding a component: customize it to SkillBridge tokens (no hard-coded colours), add reduced-motion handling if it lacks it, and check its keyboard and screen-reader behaviour.
  - The React Bits license is MIT + Commons Clause: use it inside SkillBridge, but never repackage or redistribute the components themselves.
- Keep reusable components in the frontend's shared components folder. Do not duplicate one-off variants of the same component.
- Do not add a dependency without a clear reason that you state in the plan.

### Mandatory design workflow

Before implementing a new frontend page or a substantial visual change:

1. Understand the page's purpose and its target user (check the PRD journey and requirements).
2. Inspect the existing design patterns, tokens and components.
3. Decide the layout, typography, spacing and visual hierarchy.
4. Identify any suitable React Bits components, with their dependencies.
5. Present a concise design and implementation plan.
6. **Wait for approval** before making substantial design changes.
7. Implement the approved design.
8. Check responsive behaviour (360 px, tablet, desktop), keyboard use, and all states (empty, loading, error, success).
9. Run the **Anti-generic Review Checklist** (design doc §15). Report any item that is not met, with its justification.

Never start by generating a generic SaaS template.

### Frontend engineering constraints

- JavaScript only. Do not migrate to TypeScript.
- Keep Vite. Do not replace the build tool.
- Plain CSS: global tokens/base plus CSS Modules per component. Do not introduce Tailwind, CSS-in-JS or UI kits without approval.
- Use only the approved dependencies (design doc §16): `react`, `react-dom`, `react-router`, `@phosphor-icons/react`, `@fontsource-variable/geist`, `@fontsource-variable/geist-mono`, and for development `vite`, `@vitejs/plugin-react`, `vitest`, `@testing-library/react`, `jsdom`. Pin exact versions.
- The auth token lives in `sessionStorage` and is sent only as a Bearer header. Never render untrusted HTML (`dangerouslySetInnerHTML`).
- Do not modify backend code during frontend tasks.
- Do not redesign existing pages unless asked.
- Never put API keys, credentials or secrets in frontend code or config.
- Do not commit or push unless explicitly asked.
