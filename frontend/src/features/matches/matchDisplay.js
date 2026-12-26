/** How match data is worded on screen. Scores are relevance on 0–100, never a chance of being hired. */

import { STATUS } from "@/api/resumes";

/** "80" from 79.98: whole numbers in rows; the explanation keeps the backend's own decimals. */
export const scoreNumber = (score) => (score === null || score === undefined ? "—" : String(Math.round(score)));

/** Which resumes can be matched: read, with a confirmed profile. The list comes newest first. */
export const matchableResumes = (resumes) =>
  resumes.filter((r) => r.status === STATUS.EXTRACTED && r.profile_status === "confirmed");

export const SCORE_HELP =
  "How closely your profile matches this job's description and skills, from 0 to 100. It is not a prediction of being hired.";

/** A related match: the backend found an approved related skill, not the skill itself (half credit). */
export const isRelated = (skill) => skill.match_type === "related";

/**
 * "3 of 4": how many of the job's skills of one kind the candidate has exactly. Related matches are
 * counted apart, as the backend scores them: "2 of 4, plus 1 related (counts as half)".
 */
export function coverage(matched, missing) {
  const total = matched.length + missing.length;
  if (total === 0) return null;
  const related = matched.filter(isRelated).length;
  const exact = `${matched.length - related} of ${total}`;
  return related === 0 ? exact : `${exact}, plus ${related} related (counts as half)`;
}

/** The evidence rows for the table: matched first, then missing, required before preferred. */
export function evidenceRows(explanation) {
  const matched = (list, need) =>
    list.map((s) => ({ key: `${need}-m-${s.skill}`, skill: s.skill, need, matched: true, explanation: s }));
  const missing = (list, need) => list.map((name) => ({ key: `${need}-x-${name}`, skill: name, need, matched: false }));
  return [
    ...matched(explanation.matched_required, "Required"),
    ...missing(explanation.missing_required, "Required"),
    ...matched(explanation.matched_preferred, "Preferred"),
    ...missing(explanation.missing_preferred, "Preferred"),
  ];
}

/** The breakdown sentence from the backend's statements ("The score combines …"), if present. */
export const breakdownStatement = (explanation) =>
  explanation.statements.find((s) => s.startsWith("The score combines")) ?? null;

/** Resume lines keep their bullet characters in the evidence; drop them for quoting. */
export const quoteLine = (text) => text.replace(/^\s*[•\-*–]\s*/, "");
