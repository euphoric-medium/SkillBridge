import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "@/App";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { USER, fakeBackend, json, okLogin, okMe } from "@/test/fakeBackend";

const KEY = "skillbridge.session";

function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

const type = (label, value) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const home = () => screen.findByRole("heading", { level: 1, name: "Welcome, Asha" });
const signInHeading = () => screen.findByRole("heading", { level: 2, name: "Sign in" });

async function signInThroughForm(password = "correct horse battery") {
  await signInHeading();
  type("Email", USER.email);
  type("Password", password);
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("protected routes", () => {
  it("send a signed-out visitor to sign-in", async () => {
    fakeBackend({});
    renderApp("/jobs");
    expect(await signInHeading()).toBeTruthy();
    expect(screen.queryByText(/Welcome/)).toBeNull();
  });

  it("show a new visitor the landing page at /, with the way in", async () => {
    fakeBackend({});
    renderApp("/");
    expect(await screen.findByRole("heading", { level: 1, name: "See which tech jobs fit your resume, and why." })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Sign in" }).getAttribute("href")).toBe("/sign-in");
    expect(screen.getAllByRole("link", { name: "Create a free account" })[0].getAttribute("href")).toBe("/register");
    expect(screen.queryByText(/Welcome/)).toBeNull();
  });

  it("send a signed-in visitor away from sign-in", async () => {
    fakeBackend({ "GET /users/me": okMe });
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60_000 });
    renderApp("/sign-in");
    expect(await home()).toBeTruthy();
  });
});

describe("sign in", () => {
  it("signs in with the real contract and stores the token for this tab only", async () => {
    const fetchMock = fakeBackend({ "POST /auth/login": okLogin(), "GET /users/me": okMe });
    renderApp("/sign-in");
    await signInThroughForm();
    expect(await home()).toBeTruthy();
    expect(screen.getByText(USER.email, { selector: "dd" })).toBeTruthy();

    const [, init] = fetchMock.mock.calls.find(([url]) => url.endsWith("/auth/login"));
    expect(init.body.toString()).toBe("username=asha.dev%40example.com&password=correct+horse+battery");
    expect(JSON.parse(sessionStorage.getItem(KEY)).accessToken).toBe("token-abc");
    expect(localStorage.length).toBe(0);
  });

  it("shows the generic error for wrong credentials and stores nothing", async () => {
    fakeBackend({ "POST /auth/login": () => json(401, { detail: "Incorrect email or password." }) });
    renderApp("/sign-in");
    await signInThroughForm("wrong password here");
    expect((await screen.findByRole("alert")).textContent).toContain("Incorrect email or password.");
    expect(screen.getByRole("button", { name: "Sign in" }).getAttribute("aria-disabled")).toBeNull();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("validates before sending anything and focuses the first problem", async () => {
    const fetchMock = fakeBackend({});
    renderApp("/sign-in");
    await signInHeading();
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(screen.getByText("Enter your email address.")).toBeTruthy();
    expect(screen.getByText("Enter your password.")).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByLabelText("Email"));
    expect(screen.getByLabelText("Email").getAttribute("aria-invalid")).toBe("true");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("sends one request however often the form is submitted", async () => {
    let release;
    const fetchMock = fakeBackend({
      "POST /auth/login": () => new Promise((resolve) => (release = () => resolve(okLogin()()))),
      "GET /users/me": okMe,
    });
    renderApp("/sign-in");
    await signInThroughForm();
    const button = await screen.findByRole("button", { name: "Signing in…" });
    expect(button.getAttribute("aria-disabled")).toBe("true");
    fireEvent.click(button);
    fireEvent.submit(button.closest("form"));
    expect(fetchMock.mock.calls.filter(([url]) => url.endsWith("/auth/login"))).toHaveLength(1);
    release();
    expect(await home()).toBeTruthy();
  });

  it("explains when the backend can't be reached", async () => {
    fakeBackend({ "POST /auth/login": () => Promise.reject(new TypeError("Failed to fetch")) });
    renderApp("/sign-in");
    await signInThroughForm();
    expect((await screen.findByRole("alert")).textContent).toContain("We couldn't reach SkillBridge");
  });
});

describe("after a reload", () => {
  it("restores a valid session by checking it with /users/me", async () => {
    const fetchMock = fakeBackend({ "GET /users/me": okMe });
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60_000 });
    renderApp("/");
    expect(screen.getByText("Checking your session…")).toBeTruthy();
    expect(await home()).toBeTruthy();
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe("Bearer token-abc");
  });

  it("ends a session the backend rejects", async () => {
    fakeBackend({ "GET /users/me": () => json(401, { detail: "Could not validate credentials." }) });
    saveSession({ accessToken: "revoked", expiresAt: Date.now() + 60_000 });
    renderApp("/");
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("does not use an expired token at all, but says the session ended", async () => {
    const fetchMock = fakeBackend({});
    saveSession({ accessToken: "old", expiresAt: Date.now() - 1 });
    renderApp("/");
    expect(await signInHeading()).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
    expect(screen.getByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("says the session ended under StrictMode too, where the initial state is computed twice", async () => {
    fakeBackend({});
    saveSession({ accessToken: "old", expiresAt: Date.now() - 1 });
    render(
      <StrictMode>
        <MemoryRouter initialEntries={["/jobs"]}>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </MemoryRouter>
      </StrictMode>,
    );
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("says the session ended when a rejected token is found on the sign-in page itself", async () => {
    fakeBackend({ "GET /users/me": () => json(401, { detail: "Could not validate credentials." }) });
    saveSession({ accessToken: "revoked", expiresAt: Date.now() + 60_000 });
    renderApp("/sign-in");
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("keeps the notice for a token that expired on the register page until sign-in", async () => {
    fakeBackend({});
    saveSession({ accessToken: "old", expiresAt: Date.now() - 1 });
    renderApp("/register");
    await screen.findByRole("heading", { level: 2, name: "Create your account" });
    expect(screen.queryByText(/Your session has ended/)).toBeNull(); // the register page stays as it is
    fireEvent.click(screen.getByRole("link", { name: "Sign in" }));
    expect(await screen.findByText("Your session has ended. Sign in again to continue.")).toBeTruthy();
  });

  it("shows no notice when nothing was stored, or only unreadable data", async () => {
    fakeBackend({});
    sessionStorage.setItem(KEY, "not json");
    renderApp("/sign-in");
    expect(await signInHeading()).toBeTruthy();
    expect(screen.queryByRole("status")).toBeNull();
    expect(screen.queryByText(/Your session has ended/)).toBeNull();
  });

  it("clears the notice once the person signs in again", async () => {
    fakeBackend({ "POST /auth/login": okLogin(), "GET /users/me": okMe });
    saveSession({ accessToken: "old", expiresAt: Date.now() - 1 });
    const { unmount } = renderApp("/sign-in");
    await signInThroughForm();
    expect(await home()).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("You've signed out.")).toBeTruthy();
    expect(screen.queryByText(/Your session has ended/)).toBeNull();
    unmount();
  });

  it("offers a retry when the session can't be checked", async () => {
    let up = false;
    fakeBackend({ "GET /users/me": (init) => (up ? okMe(init) : Promise.reject(new TypeError("offline"))) });
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60_000 });
    renderApp("/");
    expect(await screen.findByRole("heading", { name: "We couldn't check your session" })).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).not.toBeNull(); // a network failure is not a sign-out
    up = true;
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await home()).toBeTruthy();
  });
});

describe("ending a session", () => {
  it("signs out, clears the token and confirms it", async () => {
    fakeBackend({ "GET /users/me": okMe });
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60_000 });
    renderApp("/");
    await home();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByText("You've signed out.")).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();

    // Afterwards the wordmark leads back to the landing page, not round to sign-in again.
    fireEvent.click(screen.getByRole("link", { name: "SkillBridge home" }));
    expect(await screen.findByRole("heading", { level: 1, name: /See which tech jobs fit your resume/ })).toBeTruthy();
    expect(screen.getAllByRole("link", { name: "Create a free account" }).length).toBeGreaterThan(0);
  });

  it("still sends someone whose session expired at / to sign-in, with the notice", async () => {
    fakeBackend({});
    saveSession({ accessToken: "old", expiresAt: Date.now() - 1 });
    renderApp("/");
    expect(await signInHeading()).toBeTruthy();
    expect(screen.getByText(/Your session has ended/)).toBeTruthy();
  });

  it("keeps a long-lived session (no timer overflow)", async () => {
    fakeBackend({ "POST /auth/login": okLogin(60 * 60 * 24 * 30), "GET /users/me": okMe }); // 30 days
    renderApp("/sign-in");
    await signInThroughForm();
    await home();
    await new Promise((resolve) => setTimeout(resolve, 200));
    expect(screen.getByRole("heading", { level: 1, name: "Welcome, Asha" })).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).not.toBeNull();
  });

  it("signs out when the token expires", async () => {
    fakeBackend({ "POST /auth/login": okLogin(10.3), "GET /users/me": okMe }); // 10 s margin: ends in ~0.3 s
    renderApp("/sign-in");
    await signInThroughForm();
    await home();
    expect(
      await screen.findByText("Your session has ended. Sign in again to continue.", {}, { timeout: 3000 }),
    ).toBeTruthy();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });
});

describe("register", () => {
  const fill = (password = "blue river stone path") => {
    type("Name", "  Asha ");
    type("Email", " Asha.Dev@example.com ");
    type("Password", password);
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  };
  const registerHeading = () => screen.findByRole("heading", { level: 2, name: "Create your account" });

  it("creates the account, signs in and lands on the home page", async () => {
    let body;
    fakeBackend({
      "POST /auth/register": (init) => {
        body = JSON.parse(init.body);
        return json(201, USER);
      },
      "POST /auth/login": okLogin(),
      "GET /users/me": okMe,
    });
    renderApp("/register");
    await registerHeading();
    fill();
    expect(await home()).toBeTruthy();
    expect(body).toEqual({ email: "Asha.Dev@example.com", password: "blue river stone path", display_name: "Asha" });
  });

  it("checks the password policy before sending", async () => {
    const fetchMock = fakeBackend({});
    renderApp("/register");
    await registerHeading();
    fill("too short");
    expect(screen.getByText("Password must be at least 15 characters (you have 9).")).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByLabelText("Password"));
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("shows a taken email on the field, with a way to sign in", async () => {
    fakeBackend({ "POST /auth/register": () => json(409, { detail: "An account with this email already exists." }) });
    renderApp("/register");
    await registerHeading();
    fill();
    expect(await screen.findByText("An account with this email already exists.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Sign in instead" })).toBeTruthy();
    expect(document.activeElement).toBe(screen.getByLabelText("Email"));
  });

  it("shows backend validation messages on their fields", async () => {
    fakeBackend({
      "POST /auth/register": () =>
        json(422, { detail: [{ loc: ["body", "display_name"], msg: "Value error, Display name is required.", input: "" }] }),
    });
    renderApp("/register");
    await registerHeading();
    fill();
    expect(await screen.findByText("Display name is required.")).toBeTruthy();
    expect(screen.getByRole("alert").textContent).toContain("Check the highlighted fields.");
  });

  it("falls back to sign-in, email filled in, if the automatic sign-in fails", async () => {
    fakeBackend({
      "POST /auth/register": () => json(201, USER),
      "POST /auth/login": () => json(500, { detail: "boom" }),
    });
    renderApp("/register");
    await registerHeading();
    fill();
    expect(await screen.findByText("Your account was created. Sign in to continue.")).toBeTruthy();
    await waitFor(() => expect(screen.getByLabelText("Email").value).toBe("Asha.Dev@example.com"));
  });
});
