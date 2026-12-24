import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";
import { explicit, resume, result, run, summary } from "@/test/matchFixtures";

const OLD = "run-1";
const NEW = "run-2";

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

/** A newer completed run, an older provisional one, one that failed and one still running. */
const history = () => [
  run({ id: NEW, created_at: "2026-12-24T08:34:43Z" }),
  run({
    id: "run-failed", status: "failed", failure_message: "The matching model couldn't be loaded.", created_at: "2026-12-23T10:00:00Z",
    items: [], result_count: 0,
  }),
  run({ id: "run-pending", status: "processing", created_at: "2026-12-23T09:00:00Z", items: [], result_count: 0 }),
  run({
    id: OLD, profile_revision_number: 1, profile_confirmed: false, resume_file_hash_prefix: "aa11bb22cc33", created_at: "2026-12-22T09:15:00Z",
    // Stored as generated; the page must keep this order and never re-sort.
    items: [
      result(1, { score: 58, jobOverrides: { title: "Data Analyst Intern" }, matched_required: [explicit("SQL", "Languages: SQL", "skills")], missing_required: ["Excel"] }),
      result(2, { score: 52, jobOverrides: { title: "Backend Intern" } }),
    ],
  }),
];

/**
 * A fake match history API, `pageSize` runs a page. `calls` records every request
 * (method and path) so tests can check that viewing history never starts a run.
 */
function backend({ runs = history(), pageSize = 20, list, extra = {} } = {}) {
  const calls = [];
  const routes = {
    "GET /users/me": okMe,
    "GET /resumes": () => json(200, [resume()]),
    "GET /matches": (init, url) => {
      if (list) return list(url);
      const page = Number(url.searchParams.get("page") ?? 1);
      const items = runs.slice((page - 1) * pageSize, page * pageSize).map(summary);
      return json(200, { items, total: runs.length, page, page_size: pageSize, pages: Math.max(1, Math.ceil(runs.length / pageSize)) });
    },
    "POST /matches": () => json(201, run({ id: "should-not-happen" })),
    "GET /jobs/job-1": () => json(200, { ...result(1).job, title: "Data Analyst Intern", description: "Sample listing.", required_skills: [], preferred_skills: [], source: "sample", posted_at: "2026-12-01T00:00:00Z" }),
  };
  for (const r of runs) routes[`GET /matches/${r.id}`] = () => json(200, r);
  const fetchMock = fakeBackend({ ...routes, ...extra });
  return {
    calls: () => fetchMock.mock.calls.map(([url, init = {}]) => `${init.method ?? "GET"} ${new URL(url).pathname.replace(/^\/api\/v1/, "")}${new URL(url).search}`),
  };
}

const runRows = () => within(screen.getByRole("list", { name: "Matching runs" })).getAllByRole("listitem");
const rankedRows = () =>
  within(screen.getByRole("list", { name: "Ranked jobs" })).getAllByRole("listitem").filter((li) => li.parentElement.getAttribute("aria-label") === "Ranked jobs");

describe("match history list", () => {
  it("lists every run newest first with its date, resume version, confirmation, versions and outcome", async () => {
    const { calls } = backend();
    renderAt("/history");
    expect(await screen.findByRole("heading", { level: 2, name: "4 matching runs" })).toBeTruthy();
    const rows = runRows();
    expect(rows).toHaveLength(4);

    // Backend order, each title a link to its run.
    const links = rows.map((row) => within(row).getByRole("link"));
    expect(links.map((a) => a.getAttribute("href"))).toEqual([`/history/${NEW}`, "/history/run-failed", "/history/run-pending", `/history/${OLD}`]);
    expect(links[0].textContent).toBe(`${formatDateTime("2026-12-24T08:34:43Z")}, Asha_Resume.docx`);

    expect(rows[0].textContent).toContain("Asha_Resume.docx · Confirmed profile");
    expect(rows[0].textContent).toContain("3 jobs ranked");
    expect(rows[0].textContent).toContain("profile revision 2 · file 013d22ed5640 · all-MiniLM-L6-v2@1110a243fdf4");
    expect(rows[0].textContent).toContain("hybrid-1 (semantic 0.60, skills 0.40, experimental, uncalibrated)");

    expect(rows[1].textContent).toContain("Failed");
    expect(rows[1].textContent).toContain("The matching model couldn't be loaded.");
    expect(rows[2].textContent).toContain("Still running");

    // Provisional is said in words, not only by colour.
    expect(rows[3].textContent).toContain("Provisional: profile not confirmed");
    expect(rows[3].textContent).toContain("profile revision 1 · file aa11bb22cc33");
    expect(rows[3].textContent).toContain("2 jobs ranked");

    expect(calls()).toContain("GET /matches?page_size=20");
    expect(calls().some((c) => c.startsWith("POST"))).toBe(false);
  });

  it("pages through older runs and moves focus to the list heading", async () => {
    const runs = Array.from({ length: 23 }, (_, i) => run({ id: `run-${i}`, created_at: new Date(Date.UTC(2026, 11, 24, 12) - i * 3_600_000).toISOString() }));
    const { calls } = backend({ runs });
    renderAt("/history");
    await screen.findByRole("heading", { level: 2, name: "23 matching runs · page 1 of 2" });
    expect(runRows()).toHaveLength(20);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    const heading = await screen.findByRole("heading", { level: 2, name: "23 matching runs · page 2 of 2" });
    expect(runRows()).toHaveLength(3);
    expect(within(runRows()[0]).getByRole("link").getAttribute("href")).toBe("/history/run-20");
    expect(calls()).toContain("GET /matches?page_size=20&page=2");
    await waitFor(() => expect(document.activeElement).toBe(heading));
  });

  it("says when there are no runs yet and links to matching", async () => {
    backend({ runs: [] });
    renderAt("/history");
    expect(await screen.findByRole("heading", { name: "No matching runs yet" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Find your matches" }).getAttribute("href")).toBe("/matches");
    expect(screen.queryByRole("list", { name: "Matching runs" })).toBeNull();
  });

  it("handles a page past the end", async () => {
    backend({ runs: history() });
    renderAt("/history?page=5");
    expect(await screen.findByRole("heading", { name: "This page is empty" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Go to the first page" }).getAttribute("href")).toBe("/history");
  });

  it("shows an API error with a retry, without the server's internals", async () => {
    let fail = true;
    backend({
      list: () => (fail ? json(500, { detail: "Traceback (most recent call last): psycopg.OperationalError" }) : json(200, { items: [summary(run())], total: 1, page: 1, page_size: 20, pages: 1 })),
    });
    renderAt("/history");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("We couldn’t load your match history.");
    expect(document.body.textContent).not.toContain("Traceback");
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { level: 2, name: "1 matching run" })).toBeTruthy();
  });

  it("ends an expired session and asks to sign in again", async () => {
    let expired = false;
    fakeBackend({
      "GET /users/me": (init) => (expired ? json(401, { detail: "Could not validate credentials." }) : okMe(init)),
      "GET /matches": () => {
        expired = true;
        return json(401, { detail: "Could not validate credentials." });
      },
    });
    renderAt("/history");
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
  });

  it("is in the header navigation", async () => {
    backend();
    renderAt("/history");
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "History" }).getAttribute("aria-current")).toBe("page");
  });
});

describe("a past run", () => {
  it("opens from the list and shows its stored ranking, scores and explanations, read-only", async () => {
    const { calls } = backend();
    renderAt("/history");
    await screen.findByRole("heading", { level: 2, name: "4 matching runs" });
    fireEvent.click(within(runRows()[3]).getByRole("link"));

    expect(await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" })).toBeTruthy();
    expect(document.body.textContent).toContain(`Viewing a past run from ${formatDateTime("2026-12-22T09:15:00Z")}. Its results are shown exactly as they were saved.`);
    expect(screen.getByRole("link", { name: "See your latest matches" }).getAttribute("href")).toBe("/matches");
    // Made from an unconfirmed profile: the persistent label stays on the past run too.
    expect(document.body.textContent).toContain("Provisional: these results come from a profile you hadn’t confirmed.");
    expect(document.body.textContent).toContain("profile revision 1 · file aa11bb22cc33");

    // The stored order and scores.
    const rows = rankedRows();
    expect(rows.map((li) => within(li).getByRole("heading", { level: 3 }).textContent)).toEqual(["Data Analyst Intern", "Backend Intern"]);
    expect(rows[0].textContent).toContain("58/100relevance");
    expect(rows[0].textContent).toContain("Required skills: 1 of 2");

    // The stored explanation.
    fireEvent.click(within(rows[0]).getByRole("button", { name: /Why this match/ }));
    const table = within(rows[0]).getByRole("table");
    const cells = within(table).getAllByRole("row").slice(1).map((tr) => tr.textContent);
    expect(cells[0]).toContain("SQL");
    expect(cells[0]).toContain("Languages: SQL");
    expect(cells[1]).toContain("Excel");
    expect(cells[1]).toContain("Not in your profile");
    expect(rows[0].textContent).toContain("66.6/100 × 60% = 40.0");

    // Viewing never starts a run, and there is no way to start one here.
    expect(screen.queryByRole("button", { name: /Find my matches/ })).toBeNull();
    expect(calls().filter((c) => c.startsWith("POST"))).toEqual([]);
    expect(calls()).toContain(`GET /matches/${OLD}?page_size=20`);
  });

  it("shows why a failed run has no results", async () => {
    backend();
    renderAt("/history/run-failed");
    expect(await screen.findByText("This run failed: The matching model couldn't be loaded. No results were saved.")).toBeTruthy();
    expect(screen.queryByRole("list", { name: "Ranked jobs" })).toBeNull();
  });

  it("says an unfinished run has nothing to show yet", async () => {
    backend();
    renderAt("/history/run-pending");
    expect(await screen.findByText("This run hasn't finished yet, so it has no results to show.")).toBeTruthy();
  });

  it("shows 'Run not found' for another user's run (the API answers 404)", async () => {
    backend({ extra: { "GET /matches/someone-elses-run": () => json(404, { detail: "Matching run not found." }) } });
    renderAt("/history/someone-elses-run");
    expect(await screen.findByRole("heading", { level: 1, name: "Run not found" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "See your match history" }).getAttribute("href")).toBe("/history");
    expect(screen.queryByRole("list", { name: "Ranked jobs" })).toBeNull();
  });

  it("shows an error with a retry when the run can't load", async () => {
    let fail = true;
    backend({ extra: { [`GET /matches/${NEW}`]: () => (fail ? json(500, { detail: "boom" }) : json(200, run({ id: NEW }))) } });
    renderAt(`/history/${NEW}`);
    expect((await screen.findByRole("alert")).textContent).toContain("We couldn’t load this run.");
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" })).toBeTruthy();
  });
});

describe("moving between history, a run and its jobs", () => {
  it("goes back to the same page of history", async () => {
    const runs = Array.from({ length: 21 }, (_, i) => run({ id: `run-${i}` }));
    backend({ runs });
    renderAt("/history?page=2");
    await screen.findByRole("heading", { level: 2, name: "21 matching runs · page 2 of 2" });
    fireEvent.click(within(runRows()[0]).getByRole("link"));
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    const back = screen.getByRole("link", { name: "Back to history" });
    expect(back.getAttribute("href")).toBe("/history?page=2");
    fireEvent.click(back);
    expect(await screen.findByRole("heading", { level: 2, name: "21 matching runs · page 2 of 2" })).toBeTruthy();
  });

  it("opens a job from a past run and comes back to that run", async () => {
    backend();
    renderAt(`/history/${OLD}`);
    await screen.findByRole("heading", { level: 1, name: "Matches for Asha_Resume.docx" });
    fireEvent.click(within(rankedRows()[0]).getByRole("link", { name: "Data Analyst Intern" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Data Analyst Intern" })).toBeTruthy();
    const back = screen.getByRole("link", { name: "Back to this past run" });
    expect(back.getAttribute("href")).toBe(`/history/${OLD}`);
    fireEvent.click(back);
    expect(await screen.findByText(/Viewing a past run from/)).toBeTruthy();
    expect(rankedRows()).toHaveLength(2);
  });

  it("doesn't follow a back link to anywhere else", async () => {
    backend();
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60 * 60_000 });
    render(
      <MemoryRouter initialEntries={[{ pathname: "/jobs/job-1", state: { fromMatches: "https://example.com/history/x" } }]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>,
    );
    expect((await screen.findByRole("link", { name: "Back to jobs" })).getAttribute("href")).toBe("/jobs");
  });
});
