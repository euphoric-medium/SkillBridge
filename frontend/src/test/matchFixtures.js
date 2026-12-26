/** Matching API data in the backend's shapes (schemas in backend/app/modules/matching/schemas.py), for tests. */

export const RESUME = "r-1";
export const RUN = "run-2";

export const resume = (overrides = {}) => ({
  id: RESUME, original_filename: "Asha_Resume.docx", file_type: "docx", file_size: 48_000, status: "extracted",
  failure_code: null, failure_message: null, profile_status: "confirmed", created_at: "2026-12-22T08:00:00Z", ...overrides,
});

export const job = (n, overrides = {}) => ({
  id: `job-${n}`, title: `Job ${n}`, company_name: `Company ${n} (Sample)`, location: "Hyderabad, Telangana",
  is_remote: false, category: "backend_development", employment_type: "internship", experience_level: "internship",
  is_sample: true, status: "active", ...overrides,
});

export const explicit = (skill, line, section = "experience") => ({
  skill, candidate_skill: skill, provenance: "explicit", provenance_label: "Explicit: written in your resume",
  resume_evidence: [{ section, text: line }], supporting_entries: [], inferred_from: [], inference_reason: null,
  evidence_available: true, statement: `${skill}: written in your resume.`,
});

/** A related match (skills-2): the job's skill, backed by an approved related skill from the resume, at half credit. */
export const related = (skill, source, line, section = "experience") => ({
  ...explicit(skill, line, section),
  candidate_skill: source,
  provenance_label: "Related skill, written in your resume",
  match_type: "related",
  credit: 0.5,
  statement: `${skill}: related skill found: ${source}, written in your resume. Counts as half a match.`,
});

/** explanation-3 fields on a skill explanation: the chosen line, its strength, and entries with their origin. */
export const selected = (s, strength, primary, supporting = []) => ({
  ...s,
  evidence_strength: strength,
  primary_evidence: primary && { entry_id: null, entry_label: null, skill: s.candidate_skill, ...primary },
  supporting_entries: supporting.map((e) => ({ section: "project", origin: "extracted", edited: false, ...e })),
});

/** One result in the backend's MatchResultOut shape (values as the real API returns them). */
export function result(rank, { score = 80, jobOverrides = {}, ...overrides } = {}) {
  const matchedRequired = overrides.matched_required ?? [explicit("Python", "• Built REST APIs in Python."), explicit("SQL", "Languages: Java, SQL", "skills")];
  const missingRequired = overrides.missing_required ?? ["Docker"];
  const matchedPreferred = overrides.matched_preferred ?? [
    { ...explicit("Git", "Tools: Git"), provenance: "candidate_added", provenance_label: "Added by you during profile review", resume_evidence: [], evidence_available: false },
  ];
  const missingPreferred = overrides.missing_preferred ?? ["Kafka"];
  const strip = (s) => ({
    skill: s.skill, candidate_skill: s.candidate_skill, provenance: s.provenance, evidence: s.resume_evidence,
    inferred_from: s.inferred_from, reason: s.inference_reason,
    // skills-2 fields; fixtures without them stand for results stored before related matching (all exact).
    ...(s.match_type && { match_type: s.match_type, credit: s.credit, pending_suggestion: s.pending_suggestion ?? false }),
  });
  return {
    rank,
    job: job(rank, jobOverrides),
    hybrid_score: score,
    semantic_score: 66.63,
    semantic_cosine: 0.6663,
    required_coverage: 66.7,
    preferred_coverage: 50,
    skill_score: 61.67,
    matched_required: matchedRequired.map(strip),
    missing_required: missingRequired,
    matched_preferred: matchedPreferred.map(strip),
    missing_preferred: missingPreferred,
    unconfirmed_inferred: overrides.unconfirmed_inferred ?? ["JavaScript"],
    match_tier: overrides.match_tier ?? "weak", // quality-1; "weak" shows no tag
    explanation: {
      version: "explanation-1",
      summary: `Ranked ${rank} of 3 jobs in this run, with a relevance score of ${score.toFixed(1)}/100.`,
      ranking: { rank, jobs_in_run: 3, hybrid_score: score, tied_with_ranks: [], tie_break: null, statement: "" },
      semantic_component: { score: 66.63, weight: 0.6, contribution: 39.98 },
      skill_component: { score: 61.67, weight: 0.4, contribution: 24.67 },
      semantic: { score: 66.63, rank_in_run: rank, shared_terms: ["Python"], statement: "Semantic similarity compares the overall meaning of your profile and the job text. Both mention Python." },
      matched_required: matchedRequired,
      missing_required: missingRequired,
      matched_preferred: matchedPreferred,
      missing_preferred: missingPreferred,
      unconfirmed_inferred: overrides.unconfirmed_inferred ?? ["JavaScript"],
      statements: [
        `Ranked ${rank} of 3 jobs in this run, with a relevance score of ${score.toFixed(1)}/100.`,
        "The score combines semantic similarity (66.6/100, weight 60%) and skill match (61.7/100, weight 40%): 39.98 + 24.67.",
      ],
      semantic_weight_applied: 0.6,
      skill_weight_applied: 0.4,
      skill_component_available: true,
      score_meaning: "Relevance to the candidate's profile, not a probability of being hired.",
    },
  };
}

export function run({ id = RUN, items = [result(1, { score: 80 }), result(2, { score: 74 }), result(3, { score: 41 })], ...overrides } = {}) {
  return {
    id, resume_id: RESUME, resume_filename: "Asha_Resume.docx", profile_revision_number: 2, profile_confirmed: true,
    resume_file_hash_prefix: "013d22ed5640", status: "completed", failure_message: null,
    embedding_model_name: "sentence-transformers/all-MiniLM-L6-v2", embedding_model_version: "all-MiniLM-L6-v2@1110a243fdf4",
    skills_algorithm_version: "skills-1 (required 0.70, preferred 0.30, uncalibrated)",
    ranking_algorithm_version: "hybrid-1 (semantic 0.60, skills 0.40, experimental, uncalibrated)",
    job_count: items.length, result_count: items.length,
    created_at: "2026-12-24T08:34:43Z", started_at: "2026-12-24T08:34:44Z", completed_at: "2026-12-24T08:36:13Z",
    score_meaning: "Relevance to the candidate's profile, not a probability of being hired.",
    results: { items, total: items.length, page: 1, page_size: 20, pages: 1 },
    match_quality: null, // as in a response from before quality-1; tests set it where it matters
    ...overrides,
  };
}
export const summary = ({ results, match_quality, ...rest }) => rest;

/** The backend's run-level match quality (quality-1). */
export const quality = (state, { strong = 0, partial = 0, suggestions = false } = {}) => ({
  state, strong_count: strong, partial_count: partial, has_unconfirmed_suggestions: suggestions,
  version: "quality-1 (strong: all required skills and semantic 60+; partial: a third of required skills and semantic 52.5+; uncalibrated)",
});
