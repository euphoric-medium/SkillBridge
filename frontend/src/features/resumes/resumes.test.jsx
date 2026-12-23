import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";

import { AppRoutes } from "@/App";
import { NETWORK_MESSAGE } from "@/api/client";
import { RESUME_MAX_SIZE_BYTES } from "@/api/resumes";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { POLL_FAST_MS } from "@/features/resumes/usePolling";
import { fakeBackend, json, okMe } from "@/test/fakeBackend";

const ID = "3b0c2f4e-8d1a-4c39-9f53-0e6b7a1d2c44";

function resume(overrides = {}) {
  return {
    id: ID,
    original_filename: "Asha_Resume.pdf",
    file_type: "pdf",
    file_size: 248_000,
    status: "extracted",
    failure_code: null,
    failure_message: null,
    profile_status: "unconfirmed",
    created_at: "2026-12-22T08:15:00Z",
    ...overrides,
  };
}

function renderApp(path = "/") {
  saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60 * 60_000 });
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

const pdf = (name = "Asha_Resume.pdf", size = 1000) => new File([new Uint8Array(size)], name, { type: "application/pdf" });
const fileInput = () => screen.getByLabelText("Resume file");
const choose = (file) => fireEvent.change(fileInput(), { target: { files: [file] } });
const resumeCalls = (fetchMock, method) =>
  fetchMock.mock.calls.filter(([url, init = {}]) => url.includes("/resumes") && (init.method ?? "GET") === method);

describe("resume list on the dashboard", () => {
  it("shows each resume's status in words, with the reason when reading failed", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () =>
        json(200, [
          resume(),
          resume({ id: "b2", original_filename: "scan.pdf", status: "failed", profile_status: null,
                   failure_message: "We couldn't find any text in this file." }),
          resume({ id: "c3", original_filename: "draft.docx", file_type: "docx", status: "processing", profile_status: null }),
        ]),
    });
    renderApp();
    const list = await screen.findByRole("list", { name: "Your resumes" });
    const rows = within(list).getAllByRole("listitem");
    expect(rows).toHaveLength(3);
    expect(rows[0].textContent).toContain("Ready");
    expect(rows[0].textContent).toContain("PDF · 242 KB · Profile not reviewed yet");
    expect(rows[1].textContent).toContain("Couldn't read file");
    expect(rows[1].textContent).toContain("We couldn't find any text in this file.");
    expect(rows[2].textContent).toContain("Reading…");
    expect(within(rows[0]).getByRole("link", { name: "Asha_Resume.pdf" }).getAttribute("href")).toBe(`/resumes/${ID}`);
  });

  it("explains what to do when there are no resumes", async () => {
    fakeBackend({ "GET /users/me": okMe, "GET /resumes": () => json(200, []) });
    renderApp();
    expect(await screen.findByRole("heading", { name: "No resumes yet" })).toBeTruthy();
  });

  it("offers a retry when the list can't be loaded", async () => {
    let fail = true;
    fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () => (fail ? Promise.reject(new TypeError("offline")) : json(200, [resume()])),
    });
    renderApp();
    expect((await screen.findByText(/We couldn.t load your resumes/)).textContent).toContain(NETWORK_MESSAGE);
    fail = false;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("link", { name: "Asha_Resume.pdf" })).toBeTruthy();
  });

  it("sends the session token with every resume request", async () => {
    const fetchMock = fakeBackend({ "GET /users/me": okMe, "GET /resumes": () => json(200, []) });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });
    const [, init] = resumeCalls(fetchMock, "GET")[0];
    expect(init.headers.Authorization).toBe("Bearer token-abc");
    expect(init.credentials).toBe("omit");
  });
});

describe("uploading", () => {
  it("uploads the file, then follows it until it has been read", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    let listed = [];
    const fetchMock = fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () => json(200, listed),
      "POST /resumes": () => {
        listed = [resume({ status: "processing", profile_status: null })];
        return json(201, resume({ status: "uploaded", profile_status: null }));
      },
    });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });

    choose(pdf());
    expect(await screen.findByText("Asha_Resume.pdf is uploaded. Its progress is shown in the list below.")).toBeTruthy();
    expect(screen.getByRole("listitem").textContent).toContain("Waiting to be read");

    const [, init] = resumeCalls(fetchMock, "POST")[0];
    expect(init.body).toBeInstanceOf(FormData);
    expect(init.body.get("file").name).toBe("Asha_Resume.pdf");
    expect(init.headers.Authorization).toBe("Bearer token-abc");

    await act(() => vi.advanceTimersByTimeAsync(POLL_FAST_MS));
    await waitFor(() => expect(screen.getByRole("listitem").textContent).toContain("Reading…"));

    listed = [resume()];
    await act(() => vi.advanceTimersByTimeAsync(POLL_FAST_MS));
    await waitFor(() => expect(screen.getByRole("listitem").textContent).toContain("Ready"));

    // Nothing left in progress: no more checks.
    const checks = resumeCalls(fetchMock, "GET").length;
    await act(() => vi.advanceTimersByTimeAsync(POLL_FAST_MS * 3));
    expect(resumeCalls(fetchMock, "GET").length).toBe(checks);
  });

  it("sends only one upload while one is in progress", async () => {
    let finish;
    const fetchMock = fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () => json(200, []),
      "POST /resumes": () => new Promise((resolve) => { finish = () => resolve(json(201, resume({ status: "uploaded" }))); }),
    });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });

    choose(pdf());
    choose(pdf("second.pdf"));
    fireEvent.drop(fileInput().parentElement, { dataTransfer: { files: [pdf("third.pdf")] } });
    const button = await screen.findByRole("button", { name: "Uploading…" });
    expect(button.getAttribute("aria-disabled")).toBe("true");
    expect(fileInput().disabled).toBe(true);
    expect(resumeCalls(fetchMock, "POST")).toHaveLength(1);

    finish();
    expect(await screen.findByRole("button", { name: "Choose file" })).toBeTruthy();
  });

  it.each([
    ["a file that isn't PDF or DOCX", pdf("resume.txt"), "Only PDF (.pdf) and Word (.docx) files can be uploaded."],
    ["an empty file", pdf("empty.pdf", 0), "This file is empty."],
    ["a file over the limit", pdf("big.pdf", RESUME_MAX_SIZE_BYTES + 1), "This file is larger than the 5 MB limit."],
  ])("rejects %s before sending it", async (_, file, message) => {
    const fetchMock = fakeBackend({ "GET /users/me": okMe, "GET /resumes": () => json(200, []) });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });
    choose(file);
    expect((await screen.findByRole("alert")).textContent).toContain(message);
    expect(resumeCalls(fetchMock, "POST")).toHaveLength(0);
  });

  it.each([
    ["the server's content check", () => json(415, { detail: "This file is not a valid PDF document." }),
     "This file is not a valid PDF document."],
    ["a proxy's size limit (HTML, not JSON)", () => new Response("<html>413</html>", { status: 413, headers: { "content-type": "text/html" } }),
     "This file is larger than the 5 MB limit."],
    ["a network failure", () => Promise.reject(new TypeError("offline")), NETWORK_MESSAGE],
  ])("shows the message from %s", async (_, response, message) => {
    fakeBackend({ "GET /users/me": okMe, "GET /resumes": () => json(200, []), "POST /resumes": response });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });
    choose(pdf());
    expect((await screen.findByRole("alert")).textContent).toContain(message);
    expect(screen.getByRole("button", { name: "Choose file" })).toBeTruthy(); // ready to try again
  });

  it("ends the session when it has expired by the time of the upload", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      "GET /resumes": () => json(200, []),
      "POST /resumes": () => json(401, { detail: "Could not validate credentials." }),
    });
    renderApp();
    await screen.findByRole("heading", { name: "No resumes yet" });
    choose(pdf());
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(sessionStorage.length).toBe(0);
  });
});

describe("resume details", () => {
  it("shows the details of one resume", async () => {
    fakeBackend({ "GET /users/me": okMe, [`GET /resumes/${ID}`]: () => json(200, resume()) });
    renderApp(`/resumes/${ID}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Asha_Resume.pdf" })).toBeTruthy();
    expect(screen.getByText("Ready")).toBeTruthy();
    expect(screen.getByText("PDF · 242 KB")).toBeTruthy();
    expect(screen.getByText("Profile not reviewed yet")).toBeTruthy();
  });

  it("shows the reason when the file couldn't be read", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      [`GET /resumes/${ID}`]: () =>
        json(200, resume({ status: "failed", profile_status: null, failure_message: "This file is password-protected." })),
    });
    renderApp(`/resumes/${ID}`);
    expect((await screen.findByRole("alert")).textContent).toContain("This file is password-protected.");
  });

  it("treats someone else's or a missing resume as not found", async () => {
    fakeBackend({ "GET /users/me": okMe, [`GET /resumes/${ID}`]: () => json(404, { detail: "Resume not found." }) });
    renderApp(`/resumes/${ID}`);
    expect(await screen.findByRole("heading", { level: 1, name: "Resume not found" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Back to your dashboard" })).toBeTruthy();
  });

  it("deletes only after confirming, then returns to the dashboard", async () => {
    const fetchMock = fakeBackend({
      "GET /users/me": okMe,
      [`GET /resumes/${ID}`]: () => json(200, resume()),
      [`DELETE /resumes/${ID}`]: () => new Response(null, { status: 204 }),
      "GET /resumes": () => json(200, []),
    });
    renderApp(`/resumes/${ID}`);
    fireEvent.click(await screen.findByRole("button", { name: "Delete resume" }));

    const dialog = screen.getByRole("dialog", { name: "Delete “Asha_Resume.pdf”?" });
    expect(document.activeElement).toBe(within(dialog).getByRole("button", { name: "Cancel" }));
    fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
    expect(resumeCalls(fetchMock, "DELETE")).toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: "Delete resume" }));
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Delete resume" }));
    expect(await screen.findByText("Asha_Resume.pdf was deleted.")).toBeTruthy();
    expect(resumeCalls(fetchMock, "DELETE")).toHaveLength(1);
    expect(await screen.findByRole("heading", { name: "No resumes yet" })).toBeTruthy();
  });

  it("keeps the dialog open with the reason when deleting fails", async () => {
    fakeBackend({
      "GET /users/me": okMe,
      [`GET /resumes/${ID}`]: () => json(200, resume()),
      [`DELETE /resumes/${ID}`]: () => Promise.reject(new TypeError("offline")),
    });
    renderApp(`/resumes/${ID}`);
    fireEvent.click(await screen.findByRole("button", { name: "Delete resume" }));
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Delete resume" }));
    const dialog = screen.getByRole("dialog");
    expect((await within(dialog).findByRole("alert")).textContent).toContain(NETWORK_MESSAGE);
    expect(within(dialog).getByRole("button", { name: "Delete resume" })).toBeTruthy();
  });
});
