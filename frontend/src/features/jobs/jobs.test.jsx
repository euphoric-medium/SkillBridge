import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";
import { descriptionBlocks, paramsFromQuery, queryFromParams } from "./jobDisplay";

const DAY = 86_400_000;
const daysAgo = (n) => new Date(Date.now() - n * DAY).toISOString();

const job = (overrides = {}) => ({
  id: "a1b2c3d4-0000-4000-8000-000000000001",
  title: "Python Developer",
  company_name: "Kaveri Software Labs (Sample)",
  location: "Bengaluru, Karnataka",
  is_remote: false,
  category: "backend_development",
  employment_type: "full_time",
  experience_level: "fresher",
  is_sample: true,
  posted_at: daysAgo(2),
  required_skills: ["Python", "REST APIs", "SQL", "Git", "Linux"],
  preferred_skills: ["FastAPI", "Docker"],
  ...overrides,
});

const JOBS = [
  job(),
  job({ id: "a1b2c3d4-0000-4000-8000-000000000002", title: "Frontend Intern", company_name: "Nimbus Analytics",
        location: null, is_remote: true, category: "frontend_development", employment_type: "internship",
        experience_level: "internship", is_sample: false, required_skills: ["React"], preferred_skills: [] }),
  job({ id: "a1b2c3d4-0000-4000-8000-000000000003", title: "Data Analyst", category: "data_analytics_engineering" }),
];

const page = (items, { total = items.length, page = 1, pages = 1 } = {}) => ({ items, total, page, page_size: 10, pages });

const detail = (overrides = {}) => ({
  ...job(),
  description:
    "[Sample listing - not a real vacancy] Join our platform team to build Python services.\n\nWhat you'll do:\n\n- Write REST APIs\n- Add unit tests",
  application_url: "https://example.com/skillbridge-sample-jobs/sample-001",
  source_name: "SkillBridge sample data",
  skills: [],
  created_at: daysAgo(2),
  updated_at: daysAgo(1),
  ...overrides,
});

const resume = (overrides = {}) => ({
  id: "r1", original_filename: "Asha_Resume.pdf", file_type: "pdf", file_size: 1000, status: "extracted",
  failure_code: null, failure_message: null, profile_status: "confirmed", created_at: daysAgo(3), ...overrides,
});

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

/** A fake catalogue that records every list request's path and query. */
function catalogue({ list = () => json(200, page(JOBS)), resumes = [resume()], jobs = {} } = {}) {
  const requests = [];
  const record = (url) => {
    requests.push({ path: url.pathname.replace(/^\/api\/v1/, ""), params: Object.fromEntries(url.searchParams) });
    return list(url);
  };
  fakeBackend({
    "GET /users/me": okMe,
    "GET /resumes": () => json(200, resumes),
    "GET /jobs": (init, url) => record(url),
    "GET /jobs/search": (init, url) => record(url),
    ...Object.fromEntries(Object.entries(jobs).map(([id, body]) => [`GET /jobs/${id}`, () => body])),
  });
  return requests;
}

const rows = () => within(screen.getByRole("list", { name: "Jobs" })).getAllByRole("listitem");
const results = () => screen.getByRole("heading", { level: 2, name: /^Results:/ });
const last = (requests) => requests.at(-1);

describe("job catalogue: listing", () => {
  it("lists jobs as rows with the facts in words, the main skills and a sample marker", async () => {
    const requests = catalogue();
    renderAt("/jobs");
    await waitFor(() => expect(rows()).toHaveLength(3));

    expect(last(requests)).toEqual({ path: "/jobs", params: { page_size: "10" } });
    expect(results().textContent).toContain("3 jobs");
    const [first, second] = rows().map((row) => row.textContent);
    expect(first).toContain("Kaveri Software Labs (Sample) · Bengaluru, Karnataka");
    expect(first).toContain("Fresher (new graduate) · Full-time · Backend development");
    expect(first).toContain("Requires: Python, REST APIs, SQL, Git and 1 more");
    expect(first).toContain("Sample listing");
    expect(first).toContain("Posted 2 days ago");
    expect(second).toContain("Nimbus Analytics · Remote");
    expect(second).not.toContain("Sample listing");
    expect(within(rows()[0]).getByRole("link", { name: "Python Developer" }).getAttribute("href")).toBe(`/jobs/${JOBS[0].id}`);
  });

  it("shows skeleton rows and says it's loading while the list is on its way", async () => {
    let release;
    catalogue({ list: () => new Promise((resolve) => (release = () => resolve(json(200, page(JOBS))))) });
    const { container } = renderAt("/jobs");
    await waitFor(() => expect(results().textContent).toContain("Loading jobs…"));
    expect(container.querySelector('[aria-busy="true"]')).not.toBeNull();
    release();
    await waitFor(() => expect(rows()).toHaveLength(3));
  });

  it("shows an error with a retry when the list can't be loaded", async () => {
    let fail = true;
    catalogue({ list: () => (fail ? json(500, { detail: "boom" }) : json(200, page(JOBS))) });
    renderAt("/jobs");
    expect(await screen.findByText(/We couldn.t load jobs/)).toBeTruthy();
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => expect(rows()).toHaveLength(3));
  });
});

describe("job catalogue: search and filters", () => {
  it("searches by keyword through /jobs/search, and refuses a one-letter search without asking the server", async () => {
    const requests = catalogue();
    renderAt("/jobs");
    await waitFor(() => expect(rows()).toHaveLength(3));
    const box = screen.getByLabelText("Search jobs");

    fireEvent.change(box, { target: { value: "p" } });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(screen.getByText("Type at least 2 characters to search.")).toBeTruthy();
    expect(requests).toHaveLength(1);

    fireEvent.change(box, { target: { value: "  python   developer " } });
    fireEvent.submit(box.closest("form"));
    await waitFor(() => expect(last(requests).path).toBe("/jobs/search"));
    expect(last(requests).params).toEqual({ q: "python developer", page_size: "10" });
    await waitFor(() => expect(results().textContent).toContain("3 jobs for “python developer”"));
  });

  it("combines filters with each other and with the search, and starts again from page 1", async () => {
    const requests = catalogue();
    renderAt("/jobs?q=python&page=2");
    await waitFor(() => expect(last(requests)?.params.page).toBe("2"));

    fireEvent.change(screen.getByLabelText("Category"), { target: { value: "backend_development" } });
    fireEvent.change(screen.getByLabelText("Experience level"), { target: { value: "fresher" } });
    fireEvent.change(screen.getByLabelText("Employment type"), { target: { value: "full_time" } });
    fireEvent.click(screen.getByLabelText(/Remote only/));
    fireEvent.change(screen.getByLabelText("Location"), { target: { value: "Bengaluru" } });
    fireEvent.change(screen.getByLabelText("Company"), { target: { value: "Kaveri" } });
    fireEvent.submit(screen.getByLabelText("Company").closest("form"));

    await waitFor(() => expect(last(requests).params.company).toBe("Kaveri"));
    expect(last(requests)).toEqual({
      path: "/jobs/search",
      params: { q: "python", category: "backend_development", experience_level: "fresher", employment_type: "full_time",
                location: "Bengaluru", company: "Kaveri", remote: "true", page_size: "10" },
    });
  });

  it("keeps both of two quick filter changes", async () => {
    const requests = catalogue();
    renderAt("/jobs?category=backend_development");
    await waitFor(() => expect(rows()).toHaveLength(3));
    act(() => {
      // Both land before React re-renders, as with fast clicks.
      fireEvent.change(screen.getByLabelText("Category"), { target: { value: "" } });
      fireEvent.change(screen.getByLabelText("Experience level"), { target: { value: "fresher" } });
    });
    await waitFor(() => expect(last(requests).params).toEqual({ experience_level: "fresher", page_size: "10" }));
  });

  it("says when nothing matches, and Clear brings back every job", async () => {
    const requests = catalogue({ list: (url) => json(200, url.searchParams.has("category") ? page([]) : page(JOBS)) });
    renderAt("/jobs?category=cybersecurity");
    expect(await screen.findByRole("heading", { name: "No jobs match these filters" })).toBeTruthy();
    expect(results().textContent).toContain("0 jobs");

    fireEvent.click(screen.getAllByRole("button", { name: "Clear search and filters" }).at(-1));
    await waitFor(() => expect(rows()).toHaveLength(3));
    expect(last(requests).params).toEqual({ page_size: "10" });
    expect(screen.getByLabelText("Category").value).toBe("");
  });

  it("drops filter values from the URL that the backend wouldn't accept", async () => {
    const requests = catalogue();
    renderAt("/jobs?category=astronaut&remote=yes&page=-3");
    await waitFor(() => expect(rows()).toHaveLength(3));
    expect(last(requests).params).toEqual({ page_size: "10" });
  });
});

describe("job catalogue: pages", () => {
  it("moves between pages and takes focus to the results", async () => {
    const requests = catalogue({
      list: (url) => json(200, page(url.searchParams.get("page") === "2" ? [JOBS[2]] : JOBS.slice(0, 2), { total: 11, page: Number(url.searchParams.get("page") ?? 1), pages: 2 })),
    });
    renderAt("/jobs");
    await waitFor(() => expect(rows()).toHaveLength(2));
    expect(screen.getByText("Page 1 of 2")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Previous" }).disabled).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => expect(screen.getByText("Page 2 of 2")).toBeTruthy());
    expect(last(requests).params.page).toBe("2");
    expect(rows()).toHaveLength(1);
    await waitFor(() => expect(document.activeElement).toBe(results()));
    expect(screen.getByRole("button", { name: "Next" }).disabled).toBe(true);
  });

  it("hides paging when everything fits on one page", async () => {
    catalogue();
    renderAt("/jobs");
    await waitFor(() => expect(rows()).toHaveLength(3));
    expect(screen.queryByRole("navigation", { name: "Pages of results" })).toBeNull();
  });
});

describe("job detail", () => {
  it("shows required and preferred skills apart, the description as text, and a sample note instead of Apply", async () => {
    catalogue({ jobs: { [JOBS[0].id]: json(200, detail()) } });
    renderAt(`/jobs/${JOBS[0].id}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Python Developer" })).toBeTruthy();

    const required = screen.getByRole("region", { name: "Required (5)" });
    const preferred = screen.getByRole("region", { name: "Preferred (2)" });
    expect(within(required).getAllByRole("listitem").map((li) => li.textContent)).toEqual(["Python", "REST APIs", "SQL", "Git", "Linux"]);
    expect(within(preferred).getAllByRole("listitem").map((li) => li.textContent)).toEqual(["FastAPI", "Docker"]);

    expect(screen.getByText("Join our platform team to build Python services.")).toBeTruthy();
    expect(screen.queryByText(/\[Sample listing/)).toBeNull(); // the prefix becomes the note below
    expect(screen.getByText("Write REST APIs").tagName).toBe("LI");
    expect(screen.getByText(/It isn.t a real\s+vacancy/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: /Apply/ })).toBeNull();
    expect(screen.getByText(/source: SkillBridge sample data/)).toBeTruthy();
    for (const fact of ["Bengaluru, Karnataka", "Fresher (new graduate)", "Full-time", "Backend development"]) {
      expect(screen.getByText(fact)).toBeTruthy();
    }
  });

  it("links a real listing's application in a new tab, and never renders the description as HTML", async () => {
    const id = JOBS[1].id;
    catalogue({
      jobs: { [id]: json(200, detail({ ...JOBS[1], description: "Build <b>fast</b> pages.<img src=x onerror=alert(1)>", source_name: "Example Jobs Board", application_url: "https://jobs.example.org/123" })) },
    });
    const { container } = renderAt(`/jobs/${id}`);
    const apply = await screen.findByRole("link", { name: /Apply on Example Jobs Board/ });
    expect(apply.getAttribute("href")).toBe("https://jobs.example.org/123");
    expect(apply.getAttribute("target")).toBe("_blank");
    expect(apply.getAttribute("rel")).toBe("noopener noreferrer");
    expect(apply.textContent).toContain("(opens in a new tab)");
    expect(screen.getByText("Build <b>fast</b> pages.<img src=x onerror=alert(1)>")).toBeTruthy();
    expect(container.querySelector("article img, article b")).toBeNull();
    expect(screen.getByText("None listed.")).toBeTruthy(); // no preferred skills
  });

  it("returns to the same filtered list it was opened from", async () => {
    const requests = catalogue({ jobs: { [JOBS[0].id]: json(200, detail()) } });
    renderAt("/jobs?category=backend_development&page=2");
    await waitFor(() => expect(rows().length).toBeGreaterThan(0));
    fireEvent.click(within(rows()[0]).getByRole("link", { name: "Python Developer" }));
    await screen.findByRole("heading", { level: 1, name: "Python Developer" });

    const back = screen.getByRole("link", { name: "Back to jobs" });
    expect(back.getAttribute("href")).toBe("/jobs?category=backend_development&page=2");
    fireEvent.click(back);
    await waitFor(() => expect(screen.getByLabelText("Category").value).toBe("backend_development"));
    expect(last(requests).params).toEqual({ category: "backend_development", page: "2", page_size: "10" });
  });

  it("says when a job is gone or the link is wrong", async () => {
    catalogue({ jobs: { missing: json(404, { detail: "Job not found." }) } });
    renderAt("/jobs/missing");
    expect(await screen.findByRole("heading", { name: "Job not found" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Back to jobs" }).getAttribute("href")).toBe("/jobs");
  });
});

describe("matching entry point", () => {
  it("says matching will use the confirmed profile, newest first", async () => {
    catalogue({ resumes: [resume({ id: "new", original_filename: "New.pdf", profile_status: "unconfirmed" }), resume()] });
    renderAt("/jobs");
    expect(await screen.findByRole("heading", { name: "Ready for matching" })).toBeTruthy();
    expect(screen.getByText(/Matching will use your confirmed profile from/).textContent).toContain("Asha_Resume.pdf");
    expect(screen.getByRole("link", { name: "Edit profile" }).getAttribute("href")).toBe("/resumes/r1/profile");
  });

  it("sends an unconfirmed profile to review, and someone without a resume to upload one", async () => {
    catalogue({ resumes: [resume({ profile_status: "unconfirmed" })] });
    const { unmount } = renderAt("/jobs");
    expect(await screen.findByRole("heading", { name: "Matching needs a confirmed profile" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Review profile" }).getAttribute("href")).toBe("/resumes/r1/profile");
    unmount();

    catalogue({ resumes: [] });
    renderAt("/jobs");
    expect(await screen.findByRole("link", { name: "Upload a resume" })).toBeTruthy();
  });

  it("marks the current section in the header", async () => {
    catalogue();
    renderAt("/jobs");
    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "Jobs" }).getAttribute("aria-current")).toBe("page");
    expect(within(nav).getByRole("link", { name: "Dashboard" }).getAttribute("aria-current")).toBeNull();
  });
});

describe("job display helpers", () => {
  it("round-trips the catalogue query through the URL", () => {
    const query = queryFromParams(new URLSearchParams("q=python&location=Pune&remote=true&page=3"));
    expect(paramsFromQuery(query).toString()).toBe("q=python&location=Pune&remote=true&page=3");
  });

  it("splits a description into paragraphs and lists", () => {
    expect(descriptionBlocks({ is_sample: false, description: "One\nline.\n\n- a\n- b" })).toEqual([
      { type: "paragraph", text: "One line." },
      { type: "list", items: ["a", "b"] },
    ]);
  });
});
