import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";

const RESUME = "r-1";
const RUN = "run-2";

const resume = (overrides = {}) => ({
  id: RESUME, original_filename: "Asha_Resume.docx", file_type: "docx", file_size: 48_000, status: "extracted",
  failure_code: null, failure_message: null, profile_status: "confirmed", created_at: "2026-12-22T08:00:00Z", ...overrides,
});

const job = (n, overrides = {}) => ({
  id: `job-${n}`, title: `Job ${n}`, company_name: `Company ${n} (Sample)`, location: "Hyderabad, Telangana",
  is_remote: false, category: "backend_development", employment_type: "internship", experience_level: "internship",
  is_sample: true, status: "active", ...overrides,
});

const explicit = (skill, line, section = "experience") => ({
  skill, candidate_skill: skill, provenance: "explicit", provenance_label: "Explicit: written in your resume",
  resume_evidence: [{ section, text: line }], supporting_entries: [], inferred_from: [], inference_reason: null,
  evidence_available: true, statement: `${skill}: written in your resume.`,
});

/** One result in the backend's MatchResultOut shape (values as the real API returns them). */
function result(rank, { score = 80, jobOverrides = {}, ...overrides } = {}) {
  const matchedRequired = overrides.matched_required ?? [explicit("Python", "• Built REST APIs in Python."), explicit("SQL", "Languages: Java, SQL", "skills")];
  const missingRequired = overrides.missing_required ?? ["Docker"];
  const matchedPreferred = overrides.matched_preferred ?? [
    { ...explicit("Git", "Tools: Git"), provenance: "candidate_added", provenance_label: "Added by you during profile review", resume_evidence: [], evidence_available: false },
  ];
  const missingPreferred = overrides.missing_preferred ?? ["Kafka"];
  const strip = (s) => ({ skill: s.skill, candidate_skill: s.candidate_skill, provenance: s.provenance, evidence: s.resume_evidence, inferred_from: s.inferred_from, reason: s.inference_reason });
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

function run({ id = RUN, items = [result(1, { score: 80 }), result(2, { score: 74 }), result(3, { score: 41 })], ...overrides } = {}) {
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
    ...overrides,
  };
}
const summary = ({ results, ...rest }) => rest;
const profileOut = (revision_number = 2, status = "confirmed") => ({ resume_id: RESUME, is_latest: true, revision: { revision_number, status }, profile: {} });

function renderAt(path) {
  saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60 * 60_000 });
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

/** A fake matching API; `posts` records every POST /matches body. */
function backend({ resumes = [resume()], runs = [], detail = {}, post, profile = profileOut(), extra = {} } = {}) {
  const posts = [];
  const routes = {
    "GET /users/me": okMe,
    "GET /resumes": () => json(200, resumes),
    "GET /matches": () => json(200, { items: runs.map(summary), total: runs.length, page: 1, page_size: 20, pages: 1 }),
    "POST /matches": (init) => {
      posts.push(JSON.parse(init.body));
      return post ? post() : json(201, run({ id: "run-new" }));
    },
    [`GET /resumes/${RESUME}/profile`]: () => json(200, profile),
  };
  for (const r of runs) routes[`GET /matches/${r.id}`] = () => json(200, r);
  for (const [id, response] of Object.entries(detail)) routes[`GET /matches/${id}`] = response;
  routes["GET /matches/run-new"] ??= () => json(200, run({ id: "run-new" }));
  fakeBackend({ ...routes, ...extra });
  return posts;
}

const rows = () => within(screen.getByRole("list", { name: "Ranked jobs" })).getAllByRole("listitem").filter((li) => li.parentElement.getAttribute("aria-label") === "Ranked jobs");

describe("starting a matching run", () => {
  it("needs a confirmed profile: without one there is no button, only the way to confirm", async () => {
    const posts = backend({ resumes: [resume({ profile_status: "unconfirmed" })] });
    renderAt("/matches");
    expect(await screen.findByRole("heading", { name: "No matches yet" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Find my matches/ })).toBeNull();
    expect(screen.getByRole("link", { name: "Review and confirm your profile" }).getAttribute("href")).toBe(`/resumes/${RESUME}/profile`);
    expect(posts).toHaveLength(0);
  });

  it("starts one run for the confirmed resume, ignores repeat clicks, then shows its results", async () => {
    let release;
    const posts = backend({ post: () => new Promise((resolve) => (release = () => resolve(json(201, run({ id: "run-new" }))))) });
    renderAt("/matches");
    const button = await screen.findByRole("button", { name: "Find my matches" });
    act(() => {
      button.click();
      button.click(); // a double click
    });
    fireEvent.click(screen.getByRole("button", { name: /Finding matches/ }));
    expect(await screen.findByText(/The first run after SkillBridge starts can take a\s+minute or two/)).toBeTruthy();
    await waitFor(() => expect(posts).toEqual([{ resume_id: RESUME }]));
    release();
    expect(await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" })).toBeTruthy();
    expect(rows()).toHaveLength(3);
    expect(posts).toHaveLength(1);
  });

  it("lets the candidate choose between several confirmed resumes", async () => {
    const posts = backend({ resumes: [resume({ id: "r-new", original_filename: "New.pdf" }), resume()] });
    renderAt("/matches");
    fireEvent.change(await screen.findByLabelText("Resume to match"), { target: { value: RESUME } });
    fireEvent.click(screen.getByRole("button", { name: "Find my matches" }));
    await waitFor(() => expect(posts).toEqual([{ resume_id: RESUME }]));
  });

  it("shows the backend's reason when a run can't start, and a plain message when it fails", async () => {
    let response = () => json(409, { detail: "Confirm your profile (revision 3) before generating matches." });
    backend({ post: () => response() });
    renderAt("/matches");
    fireEvent.click(await screen.findByRole("button", { name: "Find my matches" }));
    expect(await screen.findByText("Confirm your profile (revision 3) before generating matches.")).toBeTruthy();

    response = () => json(503, { detail: { message: "Embedding model unavailable", match_run_id: "x", status: "failed" } });
    fireEvent.click(screen.getByRole("button", { name: "Find my matches" }));
    expect(await screen.findByText("The matching model isn't available right now. Try again in a few minutes.")).toBeTruthy();

    response = () => json(500, { detail: { message: "Traceback…", match_run_id: "x", status: "failed" } });
    fireEvent.click(screen.getByRole("button", { name: "Find my matches" }));
    expect(await screen.findByText(/The matching run failed, and no results were saved/)).toBeTruthy();
    expect(screen.queryByText(/Traceback/)).toBeNull();
  });
});

describe("ranked results", () => {
  it("keeps the backend's order, even where scores would sort differently", async () => {
    const odd = run({ items: [result(1, { score: 70 }), result(2, { score: 75 }), result(3, { score: 40 })] });
    backend({ runs: [odd] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    expect(rows().map((li) => within(li).getByRole("heading", { level: 3 }).textContent)).toEqual(["Job 1", "Job 2", "Job 3"]);
    expect(rows().map((li) => li.textContent.match(/(\d+)\/100/)[1])).toEqual(["70", "75", "40"]);
    expect(rows()[0].textContent).toContain("Rank 1");
  });

  it("shows the scores and which skills the candidate has and misses, in words", async () => {
    backend({ runs: [run()] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    const first = rows()[0];
    expect(first.textContent).toContain("80/100relevance");
    expect(first.textContent).toContain("Semantic 67 · Skills 62");
    expect(first.textContent).toContain("Required skills: 2 of 3");
    expect(first.textContent).toContain("Has Python");
    expect(first.textContent).toContain("Missing Docker");
    expect(first.textContent).toContain("Preferred skills: 1 of 2");
    expect(screen.getByText(/0 to 100\. It is not a prediction of being hired\./)).toBeTruthy();
    expect(screen.getByText(/profile revision 2 · file 013d22ed5640 · all-MiniLM-L6-v2@1110a243fdf4/)).toBeTruthy();
    // Relevance only: no wording about chances or likelihood of being hired (PRD FR-REC-05).
    expect(document.body.textContent).not.toMatch(/chance|likelihood|likely to be/i);
  });

  it("explains a match with the backend's evidence, and marks missing skills as not in the profile", async () => {
    backend({ runs: [run()] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    fireEvent.click(within(rows()[0]).getByRole("button", { name: "Why this match for Job 1" }));

    const table = within(rows()[0]).getByRole("table");
    const lines = within(table).getAllByRole("row").slice(1).map((tr) => tr.textContent);
    expect(lines[0]).toContain("Python");
    expect(lines[0]).toContain("Required");
    expect(lines[0]).toContain("Explicit: written in your resume");
    expect(lines[0]).toContain("“Built REST APIs in Python.”"); // the bullet is dropped, the words kept
    expect(lines[2]).toMatch(/Docker.*Required.*Not in your profile/);
    expect(lines[3]).toMatch(/Git.*Preferred.*Added by you during profile review/);
    expect(lines[3]).toContain("No resume line or profile entry backs this up.");
    expect(lines[4]).toMatch(/Kafka.*Preferred.*Not in your profile/);

    const row = within(rows()[0]);
    expect(row.getByText(/The score combines semantic similarity \(66\.6\/100, weight 60%\)/)).toBeTruthy();
    // The breakdown keeps the backend's decimals so it adds up: 66.6 × 60% = 40.0.
    expect(row.getByText("66.6/100 × 60% = 40.0", { exact: false })).toBeTruthy();
    expect(row.getByText("61.7/100 × 40% = 24.7", { exact: false })).toBeTruthy();
    expect(row.getByText(/Both mention Python\./)).toBeTruthy();
    expect(row.getByText(/Not counted: JavaScript/)).toBeTruthy();
    expect(row.getByRole("link", { name: "Review your profile" }).getAttribute("href")).toBe(`/resumes/${RESUME}/profile`);
  });

  it("opens a job from a result and comes back to the same results", async () => {
    backend({
      runs: [run()],
      extra: {
        "GET /jobs/job-2": () =>
          json(200, {
            ...job(2), posted_at: null, required_skills: ["Python"], preferred_skills: [], description: "Build APIs.",
            application_url: null, source_name: "SkillBridge sample data", skills: [],
            created_at: "2026-12-20T00:00:00Z", updated_at: "2026-12-20T00:00:00Z",
          }),
      },
    });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    fireEvent.click(within(rows()[1]).getByRole("link", { name: "Job 2" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Job 2" })).toBeTruthy();
    const back = screen.getByRole("link", { name: "Back to your matches" });
    expect(back.getAttribute("href")).toBe(`/matches/${RUN}`);
    fireEvent.click(back);
    expect(await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" })).toBeTruthy();
  });

  it("marks a job that has closed since and doesn't link to it", async () => {
    backend({ runs: [run({ items: [result(1, { jobOverrides: { status: "inactive" } })] })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    expect(rows()[0].textContent).toContain("No longer open");
    expect(within(rows()[0]).queryByRole("link", { name: "Job 1" })).toBeNull();
  });

  it("says when a run ranked no jobs", async () => {
    backend({ runs: [run({ items: [] })] });
    renderAt(`/matches/${RUN}`);
    expect(await screen.findByRole("heading", { name: "No jobs were ranked" })).toBeTruthy();
  });
});

describe("which run is shown", () => {
  it("shows the newest completed run, and says when a newer one failed", async () => {
    const failed = run({ id: "run-3", status: "failed", failure_message: "The embedding model could not be loaded.", results: { items: [], total: 0, page: 1, page_size: 20, pages: 0 } });
    backend({ runs: [failed, run()] });
    renderAt("/matches");
    expect(await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" })).toBeTruthy();
    expect(screen.getByText(/failed: The embedding model could not be loaded\. These are the results of the run before it\./)).toBeTruthy();
    expect(rows()).toHaveLength(3);
  });

  it("says when the profile has changed since the run", async () => {
    backend({ runs: [run()], profile: profileOut(3, "unconfirmed") });
    renderAt(`/matches/${RUN}`);
    expect(await screen.findByText(/revision 2 then,\s+revision 3 now/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Confirm the new version" })).toBeTruthy();
  });

  it("labels results from an unconfirmed profile as provisional", async () => {
    backend({ runs: [run({ profile_confirmed: false })] });
    renderAt(`/matches/${RUN}`);
    expect(await screen.findByText(/Provisional: these results come from a profile you hadn.t confirmed/)).toBeTruthy();
  });
});

describe("protections", () => {
  it("shows 'Results not found' for another user's run (the API answers 404)", async () => {
    backend({ detail: { "someone-elses": () => json(404, { detail: "Matching run not found." }) } });
    renderAt("/matches/someone-elses");
    expect(await screen.findByRole("heading", { name: "Results not found" })).toBeTruthy();
    expect(screen.queryByRole("list", { name: "Ranked jobs" })).toBeNull();
  });

  it("ends an expired session and asks to sign in again", async () => {
    let expired = false;
    fakeBackend({
      "GET /users/me": (init) => (expired ? json(401, { detail: "Could not validate credentials." }) : okMe(init)),
      "GET /resumes": () => json(200, [resume()]),
      "GET /matches": () => {
        expired = true;
        return json(401, { detail: "Could not validate credentials." });
      },
    });
    renderAt("/matches");
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
  });

  it("links to matches from the header", async () => {
    backend({ runs: [run()] });
    renderAt(`/matches/${RUN}`);
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "Matches" }).getAttribute("aria-current")).toBe("page");
  });
});
