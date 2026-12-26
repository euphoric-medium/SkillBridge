import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";
import { RESUME, RUN, explicit, job, quality, related, resume, result, run, selected, summary } from "@/test/matchFixtures";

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

  it("says when strong matches exist and tags each row with its tier, in words", async () => {
    const items = [result(1, { match_tier: "strong" }), result(2, { match_tier: "partial" }), result(3, { match_tier: "weak" })];
    backend({ runs: [run({ items, match_quality: quality("strong", { strong: 1, partial: 1 }) })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    expect(screen.getByText("1 job has every required skill and a closely related description.")).toBeTruthy();
    expect(screen.queryByText(/No strong match|No close match/)).toBeNull();
    expect(within(rows()[0]).getByText("Strong match")).toBeTruthy();
    expect(within(rows()[1]).getByText("Partial match")).toBeTruthy();
    expect(within(rows()[2]).queryByText(/Strong match|Partial match/)).toBeNull();
  });

  it("says there is no strong match, keeps every result, and points to unaccepted suggestions", async () => {
    const items = [result(1, { match_tier: "partial" }), result(2, { match_tier: "partial" }), result(3)];
    backend({ runs: [run({ items, match_quality: quality("partial", { partial: 2, suggestions: true }) })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    const note = screen.getByText("No strong match in this run").closest("[role=status]");
    expect(note.textContent).toContain("The closest 2 jobs share some of your required skills. Each row shows what's missing.");
    expect(note.textContent).toContain("Some skills were suggested from your resume but not accepted");
    expect(within(note).getByRole("link", { name: "Review your profile" }).getAttribute("href")).toBe(`/resumes/${RESUME}/profile`);
    expect(rows()).toHaveLength(3); // nothing is hidden
    expect(screen.queryByText(/every required skill and a closely related/)).toBeNull();
  });

  it("says when no job in the run is a close match, and still lists them in order", async () => {
    backend({ runs: [run({ match_quality: quality("none") })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    const note = screen.getByText("No close match in this run").closest("[role=status]");
    expect(note.textContent).toContain("None of the 3 jobs ranked closely match your profile.");
    expect(within(note).queryByRole("link")).toBeNull(); // no unaccepted suggestions in this run
    expect(rows().map((li) => li.querySelector("h3").textContent)).toEqual(["Job 1", "Job 2", "Job 3"]); // the backend's order
    expect(document.body.textContent).not.toMatch(/chance|likelihood|likely to be/i);
  });

  it("shows no quality message for a response without one (runs read by an older backend)", async () => {
    backend({ runs: [run()] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    expect(screen.queryByText(/No strong match|No close match|every required skill and a closely related/)).toBeNull();
    expect(screen.queryByText(/Strong match|Partial match/)).toBeNull();
  });

  it("counts a related match apart from exact matches, as the backend scores it", async () => {
    // Backend skills-2: Java exact (1) + SQL via PostgreSQL (0.5) of 3 required = 50%; CI/CD via Jenkins = 50%.
    const item = result(1, {
      matched_required: [explicit("Java", "• Built a library system in Java."), related("SQL", "PostgreSQL", "• Designed PostgreSQL tables for orders.")],
      missing_required: ["Docker"],
      matched_preferred: [related("CI/CD", "Jenkins", "Tools: Jenkins", "skills")],
      missing_preferred: [],
      unconfirmed_inferred: [],
    });
    backend({ runs: [run({ items: [item] })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    const first = rows()[0];
    expect(first.textContent).toContain("Required skills: 1 of 3, plus 1 related (counts as half)");
    expect(first.textContent).toContain("Preferred skills: 0 of 1, plus 1 related (counts as half)");
    expect(first.textContent).toContain("Has Java");
    expect(first.textContent).toContain("Related match SQL (via PostgreSQL)");
    expect(first.textContent).toContain("Preferred skills: 0 of 1, plus 1 related (counts as half) · CI/CD via Jenkins");
    expect(first.textContent).not.toContain("Has SQL");
    expect(first.textContent).not.toContain("Has CI/CD");
    expect(first.textContent).toContain("Missing Docker");

    // The table agrees: the related row names its source and says it is related, never "written in your resume" alone.
    fireEvent.click(within(first).getByRole("button", { name: "Why this match for Job 1" }));
    const lines = within(within(first).getByRole("table")).getAllByRole("row").slice(1).map((tr) => tr.textContent);
    expect(lines[0]).toMatch(/Java.*Required.*Explicit: written in your resume/);
    expect(lines[1]).toMatch(/SQL.*Required.*Related skill, written in your resume \(as “PostgreSQL”\)/);
    expect(lines[1]).toContain("“Designed PostgreSQL tables for orders.”");
    expect(lines[2]).toMatch(/Docker.*Required.*Not in your profile/);
    expect(lines[3]).toMatch(/CI\/CD.*Preferred.*Related skill, written in your resume \(as “Jenkins”\)/);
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

  it("quotes one chosen line per skill and says in words how strong it is (explanation-3)", async () => {
    const kotlin = selected(
      { ...explicit("Kotlin", "Kotlin, Android, Git", "skills"), resume_evidence: [{ section: "skills", text: "Kotlin, Android, Git" }, { section: "summary", text: "Android developer building apps in Kotlin." }] },
      "work",
      { section: "projects", text: "Android app in Kotlin with offline storage.", entry_id: "p1", entry_label: "Expense Tracker App" },
      [
        { entry_id: "p1", label: "Expense Tracker App" },
        { entry_id: "p2", label: "Notes App" },
        { entry_id: "p3", label: "Cluster lab", origin: "candidate" },
        { entry_id: "p4", label: "Weather App", edited: true },
      ],
    );
    const git = selected(explicit("Git", "Kotlin, Android, Git", "skills"), "listed", { section: "skills", text: "Kotlin, Android, Git" });
    const java = selected(
      { ...explicit("Java", "MCA graduate interested in Java.", "summary"), resume_evidence: [{ section: "summary", text: "MCA graduate interested in Java." }] },
      "mentioned",
      { section: "summary", text: "MCA graduate interested in Java." },
    );
    const docker = selected(
      { ...explicit("Docker", "", "skills"), provenance: "candidate_added", provenance_label: "Added by you", resume_evidence: [] },
      "none",
      null,
    );
    const sql = selected(
      { ...explicit("SQL", "• Designed PostgreSQL tables.", "experience"), provenance: "inferred_accepted", provenance_label: "Inferred, accepted by you", inferred_from: ["PostgreSQL"], inference_reason: "Queried with SQL." },
      "work",
      { section: "experience", text: "Designed PostgreSQL tables.", entry_id: "e1", entry_label: "Intern at Acme", skill: "PostgreSQL" },
    );
    const item = result(1, { matched_required: [kotlin, git, sql, java, docker], missing_required: [], matched_preferred: [], missing_preferred: [], unconfirmed_inferred: [] });
    backend({ runs: [run({ items: [item] })] });
    renderAt(`/matches/${RUN}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    fireEvent.click(within(rows()[0]).getByRole("button", { name: "Why this match for Job 1" }));
    const [kotlinRow, gitRow, sqlRow, javaRow, dockerRow] = within(within(rows()[0]).getByRole("table")).getAllByRole("row").slice(1);

    const k = within(kotlinRow);
    expect(k.getByText("Appears in your project: Expense Tracker App")).toBeTruthy();
    expect(k.getByText("“Android app in Kotlin with offline storage.”")).toBeTruthy();
    // The other stored lines are there, behind a closed disclosure.
    const more = kotlinRow.querySelector("details");
    expect(more.open).toBe(false);
    expect(within(more).getByText("Other resume lines (2)")).toBeTruthy();
    // The quoted entry isn't named again; the candidate's own project is named as theirs.
    expect(kotlinRow.textContent).toContain("Also in: Notes App");
    expect(kotlinRow.textContent).not.toContain("Also in: Expense Tracker App");
    expect(kotlinRow.textContent).toContain("Also in entries you added: Cluster lab");
    expect(kotlinRow.textContent).toContain("Also in entries you edited: Weather App");
    // Neither of the candidate's own entries is listed with the resume's.
    const resumeEntries = [...kotlinRow.querySelectorAll("p")].find((p) => p.textContent.startsWith("Also in: "));
    expect(resumeEntries.textContent).toBe("Also in: Notes App");

    expect(within(gitRow).getByText("Listed in your Skills section only")).toBeTruthy();
    expect(gitRow.querySelector("details")).toBeNull(); // the only line is the quoted one

    // An accepted suggestion's line names its source skill, and the label says so.
    expect(within(sqlRow).getByText("PostgreSQL appears in your experience: Intern at Acme")).toBeTruthy();
    expect(sqlRow.textContent).toContain("Inferred from PostgreSQL: Queried with SQL.");

    expect(within(javaRow).getByText("Mentioned in your summary, not in any experience or project entry")).toBeTruthy();
    expect(within(dockerRow).getByText("No resume evidence available")).toBeTruthy();
    expect(dockerRow.querySelector("blockquote")).toBeNull(); // nothing is quoted for a skill the candidate added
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
