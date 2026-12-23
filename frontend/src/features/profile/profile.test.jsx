import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";
import { toDraft, toUpdate } from "./draft";
import { profileErrors } from "./errors";

const ID = "3b0c2f4e-8d1a-4c39-9f53-0e6b7a1d2c44";
const PATH = `/resumes/${ID}/profile`;

const resume = (overrides = {}) => ({
  id: ID,
  original_filename: "Asha_Resume.docx",
  file_type: "docx",
  file_size: 48_000,
  status: "extracted",
  failure_code: null,
  failure_message: null,
  profile_status: "unconfirmed",
  created_at: "2026-12-22T08:15:00Z",
  ...overrides,
});

const value = (v) => ({ value: v, origin: "extracted", evidence: [] });
const skill = (name, provenance, extra = {}) => ({ name, provenance, inferred_from: [], reason: null, evidence: [], ...extra });

/** A fictional profile in the backend's ProfileOut shape. */
function profileOut({ revision = 1, status = "unconfirmed", skills, ...overrides } = {}) {
  return {
    resume_id: ID,
    is_latest: true,
    revision: {
      revision_number: revision,
      source: revision === 1 ? "extraction" : "candidate",
      method_version: "rules-1",
      status,
      confirmed_at: status === "confirmed" ? "2026-12-22T09:00:00Z" : null,
      created_at: "2026-12-22T08:16:00Z",
    },
    profile: {
      summary: value("Final-year computer science student."),
      personal: {
        name: value("Asha Rao"),
        email: value("asha.dev@example.com"),
        phone: value("+91 90000 00000"),
        linkedin: null,
        github: value("https://github.com/asha-example"),
        other_links: [],
      },
      education: [
        { id: "education-0", origin: "extracted", edited: false, evidence: [], institution: "Example Institute of Technology",
          degree: "B.Tech", field_of_study: "Computer Science", start_year: "2021", end_year: "2025", score: "8.4 CGPA" },
      ],
      experience: [
        { id: "experience-0", origin: "extracted", edited: false, evidence: [], title: "Software Intern", organization: "Example Labs",
          start_date: "Jun 2024", end_date: "Aug 2024", description: ["Built a dashboard in React.", "Wrote API tests."], skills: ["React"] },
      ],
      projects: [
        { id: "project-0", origin: "extracted", edited: false, evidence: [], name: "Library tracker",
          description: ["A web app for a college library."], technologies: ["Python", "FastAPI"], links: [] },
      ],
      certifications: [
        { id: "certification-0", origin: "extracted", edited: false, evidence: [], name: "Cloud Basics", issuer: "Example Academy", year: "2024" },
      ],
      skills: skills ?? [
        skill("React", "explicit"),
        skill("Python", "explicit"),
        skill("Git", "explicit"),
        skill("JavaScript", "inferred", { inferred_from: ["React"], reason: "These frameworks are built on JavaScript." }),
        skill("Docker", "inferred", { inferred_from: ["FastAPI"], reason: "Often used to deploy FastAPI services." }),
      ],
      ...overrides,
    },
  };
}

function renderAt(path = PATH) {
  saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60 * 60_000 });
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

/** A fake profile API that keeps revisions the way the backend does (enough for these tests). */
function profileServer(initial = profileOut()) {
  const state = { current: initial, puts: [], confirms: [] };
  const fetchMock = fakeBackend({
    "GET /users/me": okMe,
    [`GET /resumes/${ID}`]: () => json(200, resume({ profile_status: state.current.revision.status })),
    [`GET /resumes/${ID}/profile`]: () => json(200, state.current),
    [`PUT /resumes/${ID}/profile`]: (init) => {
      const body = JSON.parse(init.body);
      state.puts.push(body);
      if (state.onPut) return state.onPut(body);
      const old = new Map(state.current.profile.skills.map((s) => [s.name, s]));
      const next = profileOut({
        revision: state.current.revision.revision_number + 1,
        skills: body.skills.map(({ name, accepted }) => {
          const before = old.get(name);
          if (!before) return skill(name, "candidate_added");
          if (before.provenance.startsWith("inferred")) return { ...before, provenance: accepted ? "inferred_accepted" : "inferred" };
          return before;
        }),
      });
      state.current = next;
      return json(201, next);
    },
    [`POST /resumes/${ID}/profile/confirm`]: (init) => {
      const body = JSON.parse(init.body);
      state.confirms.push(body);
      state.current = { ...state.current, revision: { ...state.current.revision, status: "confirmed", confirmed_at: "2026-12-22T10:00:00Z" } };
      return json(200, state.current);
    },
  });
  return { state, fetchMock };
}

const ready = () => screen.findByRole("heading", { name: "Review your profile", level: 1 });
const skillsList = () => screen.getByRole("list", { name: "Skills used for matching" });
const footerNote = () => screen.getAllByRole("status").find((el) => el.tagName === "P" && el.className.includes("footerNote"));

describe("profile review: skills", () => {
  it("tells the four kinds of skill apart in words, and says suggestions don't count until accepted", async () => {
    profileServer(
      profileOut({
        skills: [
          skill("React", "explicit"),
          skill("TypeScript", "inferred_accepted", { inferred_from: ["Angular"] }),
          skill("Figma", "candidate_added"),
          skill("JavaScript", "inferred", { inferred_from: ["React"], reason: "These frameworks are built on JavaScript." }),
        ],
      }),
    );
    renderAt();
    await ready();

    const chips = within(skillsList()).getAllByRole("listitem").map((li) => li.textContent);
    expect(chips[0]).toContain("React");
    expect(chips[0]).toContain("From your resume");
    expect(chips[1]).toContain("Inferred, accepted by you");
    expect(chips[2]).toContain("Added by you");
    expect(chips.join(" ")).not.toContain("JavaScript"); // a suggestion is not among the counted skills

    expect(screen.getByRole("heading", { name: "Suggested from your resume" })).toBeTruthy();
    expect(screen.getByText(/aren.t used for matching until you\s+accept them/)).toBeTruthy();
    expect(screen.getByText("These frameworks are built on JavaScript.")).toBeTruthy();
    expect(screen.getByText(/Based on: React/)).toBeTruthy();
    expect(screen.getByText(/Inferred — not used in scoring until you accept\)/)).toBeTruthy();
    expect(screen.getByText("3 skills used for matching · 1 suggestion to review")).toBeTruthy();
  });

  it("sends accepted, kept and added skills, and leaves out rejected and removed ones", async () => {
    const { state } = profileServer();
    renderAt();
    await ready();

    fireEvent.click(screen.getByRole("button", { name: "Accept JavaScript" }));
    fireEvent.click(screen.getByRole("button", { name: "Reject Docker" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove Git" }));
    const add = screen.getByLabelText("Add a skill");
    fireEvent.change(add, { target: { value: "  SQL  " } });
    fireEvent.keyDown(add, { key: "Enter" });

    expect(footerNote().textContent).toBe("Unsaved changes");
    expect(screen.getByText(/Rejected this time/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    await waitFor(() => expect(footerNote().textContent).toBe("Changes saved as revision 2."));
    expect(state.puts).toHaveLength(1);
    expect(state.puts[0].base_revision).toBe(1);
    expect(state.puts[0].skills).toEqual([
      { name: "React", accepted: false },
      { name: "Python", accepted: false },
      { name: "JavaScript", accepted: true },
      { name: "SQL", accepted: false },
    ]);
    const chips = within(skillsList()).getAllByRole("listitem").map((li) => li.textContent);
    expect(chips.find((t) => t.includes("JavaScript"))).toContain("Inferred, accepted by you");
    expect(chips.find((t) => t.includes("SQL"))).toContain("Added by you");
    expect(screen.queryByText(/Rejected this time/)).toBeNull();
  });

  it("can take back a rejection or an acceptance before saving", async () => {
    const { state } = profileServer();
    renderAt();
    await ready();

    fireEvent.click(screen.getByRole("button", { name: "Reject Docker" }));
    fireEvent.click(screen.getByRole("button", { name: "Undo rejecting Docker" }));
    fireEvent.click(screen.getByRole("button", { name: "Accept JavaScript" }));
    fireEvent.click(screen.getByRole("button", { name: "Move JavaScript back to suggestions" }));

    expect(screen.getByRole("button", { name: "Accept JavaScript" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Accept Docker" })).toBeTruthy();
    expect(footerNote().textContent).toBe("No unsaved changes");
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await waitFor(() => expect(footerNote().textContent).toBe("No changes to save."));
    expect(state.puts).toHaveLength(0);
  });

  it("checks a new skill straight away: empty, already listed, or a suggestion's name", async () => {
    profileServer();
    renderAt();
    await ready();
    const add = screen.getByLabelText("Add a skill");

    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    expect(screen.getByText("Type the skill's name first.")).toBeTruthy();

    fireEvent.change(add, { target: { value: "react" } });
    fireEvent.keyDown(add, { key: "Enter" });
    expect(screen.getByText("React is already in your skills.")).toBeTruthy();
    expect(add.getAttribute("aria-invalid")).toBe("true");

    fireEvent.change(add, { target: { value: "javascript" } });
    fireEvent.keyDown(add, { key: "Enter" });
    expect(screen.queryByRole("button", { name: "Accept JavaScript" })).toBeNull();
    const chip = within(skillsList()).getAllByRole("listitem").find((li) => li.textContent.includes("JavaScript"));
    expect(chip.textContent).toContain("Inferred, accepted by you");
  });

  it("moves focus to the next suggestion after accepting one", async () => {
    profileServer();
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Accept JavaScript" }));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Accept Docker" })));
    fireEvent.click(screen.getByRole("button", { name: "Accept Docker" }));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Your skills" })));
  });
});

describe("profile review: entries", () => {
  it("edits, adds and removes entries, keeping ids and splitting lines", async () => {
    const { state } = profileServer();
    renderAt();
    await ready();

    fireEvent.click(screen.getByRole("button", { name: "Edit Software Intern" }));
    const title = screen.getByLabelText("Job title");
    expect(document.activeElement).toBe(title);
    fireEvent.change(title, { target: { value: "Software Engineering Intern" } });
    fireEvent.change(screen.getByLabelText("What you did"), { target: { value: "Built a dashboard in React.\n\n  Wrote API tests.  \nFixed bugs." } });
    fireEvent.click(screen.getByRole("button", { name: "Done editing Software Engineering Intern" }));
    expect(screen.getByRole("heading", { name: "Software Engineering Intern" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Remove Cloud Basics" }));
    expect(screen.getByText("No certifications were found.")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Add a project" }));
    fireEvent.change(screen.getByLabelText("Project name"), { target: { value: "Exam timetable bot" } });
    fireEvent.change(screen.getAllByLabelText("Technologies").at(-1), { target: { value: "Python, Telegram API" } });

    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await waitFor(() => expect(state.puts).toHaveLength(1));
    const sent = state.puts[0];
    expect(sent.experience).toEqual([
      { id: "experience-0", title: "Software Engineering Intern", organization: "Example Labs", start_date: "Jun 2024",
        end_date: "Aug 2024", description: ["Built a dashboard in React.", "Wrote API tests.", "Fixed bugs."], skills: ["React"] },
    ]);
    expect(sent.certifications).toEqual([]);
    expect(sent.projects[1]).toEqual({ id: null, name: "Exam timetable bot", description: [], technologies: ["Python", "Telegram API"], links: [] });
    expect(sent.personal.linkedin).toBeNull(); // blank stays null, not ""
  });

  it("shows the backend's validation errors on the fields they belong to", async () => {
    const { state } = profileServer();
    state.onPut = () =>
      json(422, {
        detail: [
          { loc: ["body", "education", 0, "end_year"], msg: "String should match pattern '^((19|20)\\d{2}|Present)$'", type: "string_pattern_mismatch", input: "soon" },
          { loc: ["body", "experience", 0], msg: "Value error, end_date must not be before start_date.", type: "value_error" },
          { loc: ["body", "personal", "email"], msg: "value is not a valid email address: An email address must have an @-sign.", type: "value_error" },
        ],
      });
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Edit Example Institute of Technology" }));
    fireEvent.change(screen.getByLabelText("End year"), { target: { value: "soon" } });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Nothing was saved. 3 details need fixing");
    await waitFor(() => expect(document.activeElement.contains(alert)).toBe(true));

    expect(screen.getByLabelText("End year").getAttribute("aria-invalid")).toBe("true");
    expect(screen.getByText('Enter a year, like 2025, or "Present", or "Expected 2026".')).toBeTruthy();
    // The experience entry opened by itself, with the error on its end date.
    expect(screen.getByLabelText("End").getAttribute("aria-invalid")).toBe("true");
    expect(screen.getByText("The end date can't be before the start date.")).toBeTruthy();
    expect(screen.getByLabelText("Email").getAttribute("aria-invalid")).toBe("true");
    expect(footerNote().textContent).toBe("Unsaved changes"); // the edits are still there
  });
});

describe("profile review: saving and confirming", () => {
  it("saves and confirms in one step, then shows the profile as confirmed", async () => {
    const { state } = profileServer();
    renderAt();
    await ready();
    expect(screen.getByRole("button", { name: "Confirm profile" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Accept JavaScript" }));
    fireEvent.click(screen.getByRole("button", { name: "Save and confirm" }));

    expect(await screen.findByText(/Profile confirmed\. Matching will use this version\. You can still edit it/)).toBeTruthy();
    expect(state.puts).toHaveLength(1);
    expect(state.confirms).toEqual([{ revision_number: 2 }]);
    expect(screen.getByText(/revision 2 · confirmed/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Confirm profile|Save and confirm/ })).toBeNull();
  });

  it("confirms without saving when nothing changed", async () => {
    const { state } = profileServer();
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Confirm profile" }));
    await screen.findByText(/Profile confirmed\. Matching will use this version\. You can still/);
    expect(state.puts).toHaveLength(0);
    expect(state.confirms).toEqual([{ revision_number: 1 }]);
  });

  it("lets a confirmed profile be edited again, and says it will need confirming again", async () => {
    const { state } = profileServer(profileOut({ status: "confirmed" }));
    renderAt();
    await ready();
    expect(screen.getByText("Confirmed")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Remove Git" }));
    expect(screen.getByText(/You.re changing a confirmed profile/)).toBeTruthy();
    expect(footerNote().textContent).toBe("Unsaved changes · will need confirming again");

    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await waitFor(() => expect(footerNote().textContent).toBe("Changes saved as revision 2."));
    expect(screen.getByText(/revision 2 · not confirmed/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Confirm profile" })).toBeTruthy();
    expect(state.confirms).toHaveLength(0);
  });

  it("discards unsaved edits", async () => {
    profileServer();
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Remove Git" }));
    fireEvent.click(screen.getByRole("button", { name: "Discard changes" }));
    expect(within(skillsList()).getByText("Git")).toBeTruthy();
    expect(footerNote().textContent).toBe("Your changes were discarded.");
  });

  it("explains a conflict with another save and reloads the latest version", async () => {
    const { state, fetchMock } = profileServer();
    state.onPut = () =>
      json(409, { detail: "The profile has changed since you opened it (latest revision is 2). Reload it and apply your edits again." });
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Remove Git" }));
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    await screen.findByText(/changed somewhere else/);
    state.current = profileOut({ revision: 2 });
    const before = fetchMock.mock.calls.length;
    fireEvent.click(screen.getByRole("button", { name: "Reload the latest version" }));
    await screen.findByText(/revision 2 · not confirmed/);
    expect(fetchMock.mock.calls.length).toBeGreaterThan(before);
    expect(within(skillsList()).getByText("Git")).toBeTruthy(); // the reloaded version, not the lost edit
  });

  it("does not send the same save twice while one is in progress", async () => {
    const { state } = profileServer();
    let release;
    state.onPut = () => new Promise((resolve) => (release = () => resolve(json(201, profileOut({ revision: 2 })))));
    renderAt();
    await ready();
    fireEvent.click(screen.getByRole("button", { name: "Remove Git" }));
    const save = screen.getByRole("button", { name: "Save changes" });
    act(() => {
      save.click(); // a double click: both land before React re-renders the button
      save.click();
    });
    fireEvent.click(screen.getByRole("button", { name: /Saving/ }));
    fireEvent.click(screen.getByRole("button", { name: "Save and confirm" }));
    await waitFor(() => expect(state.puts).toHaveLength(1));
    release();
    await waitFor(() => expect(footerNote().textContent).toBe("Changes saved as revision 2."));
    expect(state.puts).toHaveLength(1);
    expect(state.confirms).toHaveLength(0);
  });
});

describe("profile review: page states and entry points", () => {
  it("says there is nothing to review while the resume is still being read", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      [`GET /resumes/${ID}`]: () => json(200, resume({ status: "processing", profile_status: null })),
    });
    renderAt();
    expect(await screen.findByRole("heading", { name: "There’s no profile to review yet" })).toBeTruthy();
    expect(screen.getByText(/still reading this resume/)).toBeTruthy();
  });

  it("shows not found for someone else's or a deleted resume", async () => {
    fakeBackend({ "GET /users/me": okMe, [`GET /resumes/${ID}`]: () => json(404, { detail: "Resume not found." }) });
    renderAt();
    expect(await screen.findByRole("heading", { name: "Resume not found" })).toBeTruthy();
  });

  it("offers a retry when the profile can't be loaded", async () => {
    let fail = true;
    fakeBackend({
      "GET /users/me": okMe,
      [`GET /resumes/${ID}`]: () => json(200, resume()),
      [`GET /resumes/${ID}/profile`]: () => (fail ? json(500, { detail: "boom" }) : json(200, profileOut())),
    });
    renderAt();
    expect(await screen.findByText(/We couldn.t load your profile/)).toBeTruthy();
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await ready();
  });

  it("links to the review from the dashboard and the resume page once the resume is read", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () => json(200, [resume(), resume({ id: "b2", original_filename: "draft.pdf", status: "processing", profile_status: null })]),
      [`GET /resumes/${ID}`]: () => json(200, resume()),
    });
    renderAt("/");
    const list = await screen.findByRole("list", { name: "Your resumes" });
    const link = within(list).getByRole("link", { name: "Review profile for Asha_Resume.docx" });
    expect(link.getAttribute("href")).toBe(PATH);
    expect(within(list).queryByRole("link", { name: /for draft\.pdf/ })).toBeNull();
  });

  it("shows a primary Review profile action on the resume page", async () => {
    fakeBackend({ "GET /users/me": okMe, [`GET /resumes/${ID}`]: () => json(200, resume()) });
    renderAt(`/resumes/${ID}`);
    const link = await screen.findByRole("link", { name: "Review profile" });
    expect(link.getAttribute("href")).toBe(PATH);
  });
});

describe("profile draft conversion", () => {
  it("round-trips a profile into the exact update the backend accepts", () => {
    const update = toUpdate(toDraft(profileOut()));
    expect(Object.keys(update).sort()).toEqual(
      ["base_revision", "certifications", "education", "experience", "personal", "projects", "skills", "summary"].sort(),
    );
    expect(update.education[0]).toEqual({ id: "education-0", institution: "Example Institute of Technology", degree: "B.Tech",
      field_of_study: "Computer Science", start_year: "2021", end_year: "2025", score: "8.4 CGPA" });
    expect(update.skills.find((s) => s.name === "JavaScript")).toEqual({ name: "JavaScript", accepted: false });
  });

  it("puts errors on entries by key, so they stay put when another entry is removed", () => {
    const draft = toDraft(profileOut());
    const errors = profileErrors(
      [
        { loc: ["body", "education", 0], msg: "Value error, Enter the institution or the degree." },
        { loc: ["body", "skills", 1, "name"], msg: '"Python" is listed twice.' },
        { loc: ["body", "projects", 0, "links", 0], msg: "String should have at least 4 characters" },
      ],
      draft,
    );
    expect(errors).toEqual({
      "education.education-0": "Enter the institution or the degree.",
      "skills.python": '"Python" is listed twice.',
      "projects.project-0.links": "Enter a full link, like https://github.com/yourname.",
    });
  });
});
