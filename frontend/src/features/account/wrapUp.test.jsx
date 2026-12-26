/** The landing page demo, the relevance meter, the wake-up notice and deleting an account. */
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AppRoutes } from "@/App";
import { request, SLOW_AFTER_MS } from "@/api/client";
import { AuthProvider } from "@/auth/AuthProvider";
import { saveSession } from "@/auth/tokenStorage";
import { RelevanceMeter } from "@/components/RelevanceMeter/RelevanceMeter";
import { WakeNotice } from "@/components/WakeNotice/WakeNotice";
import { USER, fakeBackend, json, okMe } from "@/test/fakeBackend";

function renderApp(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe("landing page demo", () => {
  it("shows skill counts, not percentages, and highlights the line behind a picked skill", async () => {
    fakeBackend({});
    renderApp("/");
    const jobs = await screen.findByRole("group", { name: "Sample jobs" });
    const tabs = within(jobs).getAllByRole("button");
    expect(tabs.map((t) => t.textContent)).toEqual([
      "7/8 skills, Frontend developer",
      "4/6 skills, UI engineer",
      "4/7 skills, Full-stack developer",
    ]);
    expect(jobs.textContent).not.toContain("%");

    fireEvent.click(tabs[1]);
    expect(tabs[1].getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByText("4 of 6 skills found in the resume")).toBeTruthy();
    expect(screen.getByText("Storybook")).toBeTruthy(); // missing for this job

    fireEvent.click(screen.getByRole("button", { name: "Figma" }));
    expect(screen.getByRole("button", { name: "Figma" }).getAttribute("aria-pressed")).toBe("true");
    const mark = screen.getByText("Figma designs");
    expect(mark.tagName).toBe("MARK");
    expect(mark.className).toMatch(/pick/);
  });
});

describe("relevance meter", () => {
  it("fills one segment per tier and names the tier in words", () => {
    const { container, rerender } = render(<RelevanceMeter tier="strong" />);
    const filled = () => container.querySelectorAll('[aria-hidden="true"] > span[class*="filled"]').length;
    expect(screen.getByText("Strong match")).toBeTruthy();
    expect(filled()).toBe(3);
    rerender(<RelevanceMeter tier="partial" />);
    expect(screen.getByText("Partial match")).toBeTruthy();
    expect(filled()).toBe(2);
    rerender(<RelevanceMeter tier="weak" />);
    expect(screen.getByText("Weak match")).toBeTruthy();
    expect(filled()).toBe(1);
    rerender(<RelevanceMeter tier={undefined} />);
    expect(container.textContent).toBe("");
  });
});

describe("wake-up notice", () => {
  afterEach(() => vi.useRealTimers());

  it("appears only while a request has been waiting a while, and goes when it answers", async () => {
    vi.useFakeTimers();
    let answer;
    vi.stubGlobal("fetch", vi.fn(() => new Promise((resolve) => (answer = resolve))));
    render(<WakeNotice />);
    const pending = request("/jobs", { token: "t" });

    expect(screen.queryByText(/taking longer than usual/)).toBeNull();
    await act(async () => vi.advanceTimersByTime(SLOW_AFTER_MS + 10));
    expect(screen.getByRole("status").textContent).toMatch(/can take up to a minute to start/);

    await act(async () => {
      answer(new Response(JSON.stringify({ items: [] }), { status: 200, headers: { "Content-Type": "application/json" } }));
      await pending;
    });
    expect(screen.queryByText(/taking longer than usual/)).toBeNull();
  });
});

describe("deleting the account", () => {
  const signedIn = (routes) => {
    const fetchMock = fakeBackend({ "GET /users/me": okMe, "GET /resumes": () => json(200, []), ...routes });
    saveSession({ accessToken: "token-abc", expiresAt: Date.now() + 60_000 });
    renderApp("/");
    return fetchMock;
  };

  it("asks for the password, then ends the session and says the account is gone", async () => {
    const fetchMock = signedIn({ "DELETE /users/me": () => new Response(null, { status: 204 }) });
    fireEvent.click(await screen.findByRole("button", { name: "Delete account" }));
    const dialog = screen.getByRole("dialog", { hidden: true });
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "correct horse battery" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete account", hidden: true }));

    expect(await screen.findByText("Your account and everything in it have been deleted.")).toBeTruthy();
    const [, init] = fetchMock.mock.calls.find(([, i]) => i?.method === "DELETE");
    expect(JSON.parse(init.body)).toEqual({ password: "correct horse battery" });
    expect(init.headers.Authorization).toBe("Bearer token-abc");
    expect(sessionStorage.getItem("skillbridge.session")).toBeNull();
  });

  it("keeps the account and shows the reason when the password is wrong", async () => {
    signedIn({ "DELETE /users/me": () => json(403, { detail: "That password isn't right." }) });
    fireEvent.click(await screen.findByRole("button", { name: "Delete account" }));
    const dialog = screen.getByRole("dialog", { hidden: true });
    fireEvent.change(within(dialog).getByLabelText("Password"), { target: { value: "wrong one" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Delete account", hidden: true }));

    expect(await within(dialog).findByText("That password isn't right.")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1, name: `Welcome, ${USER.display_name}` })).toBeTruthy();
    await waitFor(() => expect(sessionStorage.getItem("skillbridge.session")).not.toBeNull());
  });
});
