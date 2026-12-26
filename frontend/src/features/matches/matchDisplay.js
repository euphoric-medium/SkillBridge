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

/** Row tags for the backend's match tier (quality-1); a weak match has no tag. */
export const TIER_LABELS = { strong: "Strong match", partial: "Partial match" };

const jobs = (n) => `${n} ${n === 1 ? "job" : "jobs"}`;

/**
 * What the backend's run-level match quality means, in words (null: nothing to say, e.g. an older run).
 * `total`: how many jobs the run ranked. Never a chance of being hired: only how close the matches are.
 */
export function qualityMessage(quality, total) {
  if (!quality) return null;
  if (quality.state === "strong") {
    return {
      kind: "strong",
      text: `${jobs(quality.strong_count)} ${quality.strong_count === 1 ? "has" : "have"} every required skill and a closely related description.`,
    };
  }
  if (quality.state === "partial") {
    return {
      kind: "partial",
      title: "No strong match in this run",
      text: `${quality.partial_count === 1 ? "The closest job shares" : `The closest ${quality.partial_count} jobs share`} some of your required skills. Each row shows what's missing.`,
    };
  }
  return {
    kind: "none",
    title: "No close match in this run",
    text: `None of the ${jobs(total)} ranked closely match your profile. They're still listed in order, so you can see the nearest ones.`,
  };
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

const PLACES = { summary: "summary", certifications: "certifications", header: "resume heading" };

/**
 * explanation-3: where the quoted line comes from, in words ("Appears in your project: Shop App").
 * Null for explanation-2 results, which have no evidence_strength.
 * For an accepted suggestion or a related match the line names the source skill, so the label says so.
 */
export function strengthLabel(s) {
  const p = s.primary_evidence;
  if (!s.evidence_strength) return null;
  if (!p) return "No resume evidence available";
  const own = p.skill === s.skill || p.skill === s.candidate_skill;
  const subject = (verb, is = "") => (own ? verb.charAt(0).toUpperCase() + verb.slice(1) : `${p.skill} ${is}${verb}`);
  if (s.evidence_strength === "work") {
    const where = p.section === "experience" ? "your experience" : "your project";
    return `${subject("appears")} in ${where}${p.entry_label ? `: ${p.entry_label}` : ""}`;
  }
  if (s.evidence_strength === "mentioned") {
    return `${subject("mentioned", "is ")} in your ${PLACES[p.section] ?? "resume"}, not in any experience or project entry`;
  }
  return `${subject("listed", "is ")} in your Skills section only`;
}

/** explanation-3: stored resume lines other than the quoted one. */
export const otherLines = (s) =>
  s.primary_evidence ? s.resume_evidence.filter((line) => quoteLine(line.text) !== s.primary_evidence.text) : s.resume_evidence;

/**
 * explanation-3: entries from the resume (other than the quoted one), entries the candidate added,
 * and resume entries the candidate edited. Added and edited entries are never resume evidence.
 */
export function entryGroups(s) {
  const quoted = s.primary_evidence?.entry_id;
  const entries = s.supporting_entries ?? [];
  const added = (e) => e.origin === "candidate";
  const edited = (e) => !added(e) && e.edited;
  return {
    resume: entries.filter((e) => !added(e) && !edited(e) && e.entry_id !== quoted),
    added: entries.filter(added),
    edited: entries.filter(edited),
  };
}
