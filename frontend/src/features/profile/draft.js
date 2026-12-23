/**
 * Converts between the server's profile (ProfileOut) and an editable draft, and from
 * the draft to the exact ProfileUpdate the backend accepts.
 *
 * The draft holds plain strings for every input. List fields (description lines,
 * links) are one item per line; skill lists (technologies) are comma-separated.
 * Provenance is never sent: the server decides it from {name, accepted} alone.
 */

export const PROVENANCE = {
  EXPLICIT: "explicit",
  INFERRED: "inferred",
  ACCEPTED: "inferred_accepted",
  ADDED: "candidate_added",
};

/** Skills that count for matching (backend COUNTED_PROVENANCES). */
export const countsForMatching = (skill) => skill.provenance !== PROVENANCE.INFERRED;

const text = (value) => value ?? "";
const lines = (list) => (list ?? []).join("\n");
const commas = (list) => (list ?? []).join(", ");
let nextKey = 1;
const newKey = () => `new-${nextKey++}`;

export const SECTIONS = {
  experience: {
    fields: ["title", "organization", "start_date", "end_date"],
    lines: ["description"],
    commas: ["skills"],
  },
  projects: { fields: ["name"], lines: ["description", "links"], commas: ["technologies"] },
  education: { fields: ["institution", "degree", "field_of_study", "start_year", "end_year", "score"], lines: [], commas: [] },
  certifications: { fields: ["name", "issuer", "year"], lines: [], commas: [] },
};

function entryToDraft(section, entry) {
  const { fields, lines: lineFields, commas: commaFields } = SECTIONS[section];
  const draft = { key: entry.id, id: entry.id, origin: entry.origin, edited: entry.edited };
  for (const f of fields) draft[f] = text(entry[f]);
  for (const f of lineFields) draft[f] = lines(entry[f]);
  for (const f of commaFields) draft[f] = commas(entry[f]);
  return draft;
}

export function emptyEntry(section) {
  const { fields, lines: lineFields, commas: commaFields } = SECTIONS[section];
  const draft = { key: newKey(), id: null, origin: "candidate", edited: false };
  for (const f of [...fields, ...lineFields, ...commaFields]) draft[f] = "";
  return draft;
}

export function toDraft(profileOut) {
  const p = profileOut.profile;
  const personal = p.personal ?? {};
  return {
    baseRevision: profileOut.revision.revision_number,
    summary: text(p.summary?.value),
    personal: {
      name: text(personal.name?.value),
      email: text(personal.email?.value),
      phone: text(personal.phone?.value),
      linkedin: text(personal.linkedin?.value),
      github: text(personal.github?.value),
      other_links: lines((personal.other_links ?? []).map((link) => link.value)),
    },
    experience: (p.experience ?? []).map((e) => entryToDraft("experience", e)),
    projects: (p.projects ?? []).map((e) => entryToDraft("projects", e)),
    education: (p.education ?? []).map((e) => entryToDraft("education", e)),
    certifications: (p.certifications ?? []).map((e) => entryToDraft("certifications", e)),
    skills: (p.skills ?? []).map((s) => ({
      name: s.name,
      provenance: s.provenance,
      reason: s.reason ?? null,
      inferredFrom: s.inferred_from ?? [],
    })),
  };
}

const orNull = (value) => (value.trim() ? value.trim() : null);
const splitLines = (value) => value.split("\n").map((v) => v.trim()).filter(Boolean);
const splitCommas = (value) => value.split(/[,\n]/).map((v) => v.trim()).filter(Boolean);

function entryToUpdate(section, entry) {
  const { fields, lines: lineFields, commas: commaFields } = SECTIONS[section];
  const out = { id: entry.id };
  for (const f of fields) out[f] = orNull(entry[f]);
  for (const f of lineFields) out[f] = splitLines(entry[f]);
  for (const f of commaFields) out[f] = splitCommas(entry[f]);
  return out;
}

/** The request body for PUT /resumes/{id}/profile. */
export function toUpdate(draft) {
  const personal = draft.personal;
  return {
    base_revision: draft.baseRevision,
    summary: orNull(draft.summary),
    personal: {
      name: orNull(personal.name),
      email: orNull(personal.email),
      phone: orNull(personal.phone),
      linkedin: orNull(personal.linkedin),
      github: orNull(personal.github),
      other_links: splitLines(personal.other_links),
    },
    experience: draft.experience.map((e) => entryToUpdate("experience", e)),
    projects: draft.projects.map((e) => entryToUpdate("projects", e)),
    education: draft.education.map((e) => entryToUpdate("education", e)),
    certifications: draft.certifications.map((e) => entryToUpdate("certifications", e)),
    // Every kept skill is sent; an inferred one is only "accepted" when the candidate said so.
    // Rejected suggestions and removed skills are simply not in the list.
    skills: draft.skills.map((s) => ({ name: s.name, accepted: s.provenance === PROVENANCE.ACCEPTED })),
  };
}

/** True when saving would send something different from what was loaded. */
export function isDirty(draft, saved) {
  return JSON.stringify(toUpdate(draft)) !== JSON.stringify(toUpdate(saved));
}
