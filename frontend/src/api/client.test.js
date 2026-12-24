import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, NETWORK_MESSAGE, SERVER_MESSAGE, request, setUnauthorizedHandler } from "@/api/client";
import { fakeBackend, json } from "@/test/fakeBackend";

describe("request", () => {
  afterEach(() => setUnauthorizedHandler(null));

  it("builds the URL from VITE_API_BASE_URL and sends form data without cookies", async () => {
    const fetchMock = fakeBackend({ "POST /auth/login": () => json(200, { ok: true }) });
    await request("/auth/login", { method: "POST", form: { username: "a@b.co", password: "pw" } });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://api.test/api/v1/auth/login");
    expect(init.body).toBeInstanceOf(URLSearchParams);
    expect(init.body.toString()).toBe("username=a%40b.co&password=pw");
    expect(init.credentials).toBe("omit");
  });

  it("sends JSON and the bearer token", async () => {
    const fetchMock = fakeBackend({ "POST /x": () => json(201, { id: 1 }) });
    await expect(request("/x", { method: "POST", json: { a: 1 }, token: "t" })).resolves.toEqual({ id: 1 });
    const init = fetchMock.mock.calls[0][1];
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(init.headers.Authorization).toBe("Bearer t");
    expect(init.body).toBe('{"a":1}');
  });

  it("turns a 422 into field messages and drops the echoed input", async () => {
    fakeBackend({
      "POST /auth/register": () =>
        json(422, {
          detail: [
            { type: "value_error", loc: ["body", "email"], msg: "value is not a valid email address: no @", input: "bad" },
            { type: "value_error", loc: ["body", "password"], msg: "Value error, Password must be at least 15 characters.", input: "secret-pass" },
          ],
        }),
    });
    const error = await request("/auth/register", { method: "POST", json: {} }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(422);
    expect(error.fieldErrors).toEqual({
      email: "Enter a valid email address, like name@example.com.",
      password: "Password must be at least 15 characters.",
    });
    expect(JSON.stringify(error)).not.toContain("secret-pass");
  });

  it("uses the backend's message for 401 and 409", async () => {
    fakeBackend({
      "POST /auth/login": () => json(401, { detail: "Incorrect email or password." }),
      "POST /auth/register": () => json(409, { detail: "An account with this email already exists." }),
    });
    await expect(request("/auth/login", { method: "POST" })).rejects.toMatchObject({
      status: 401,
      message: "Incorrect email or password.",
    });
    await expect(request("/auth/register", { method: "POST" })).rejects.toMatchObject({ status: 409 });
  });

  it("hides server error details", async () => {
    fakeBackend({ "GET /x": () => json(500, { detail: "Traceback: psycopg.OperationalError at db-host" }) });
    await expect(request("/x")).rejects.toMatchObject({ status: 500, message: SERVER_MESSAGE });
  });

  it("handles non-JSON error bodies", async () => {
    fakeBackend({ "GET /x": () => new Response("<html>Bad gateway</html>", { status: 502 }) });
    await expect(request("/x")).rejects.toMatchObject({ status: 502, message: SERVER_MESSAGE });
  });

  it("reports a request cancelled while its body arrives as a cancellation, not as an empty success", async () => {
    const aborted = Object.assign(new Error("The operation was aborted."), { name: "AbortError" });
    const response = new Response("{}", { status: 200, headers: { "content-type": "application/json" } });
    response.json = () => Promise.reject(aborted);
    vi.stubGlobal("fetch", vi.fn(async () => response));
    await expect(request("/jobs")).rejects.toMatchObject({ name: "AbortError" });
  });

  it("reports an unreachable backend as a network error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(request("/x")).rejects.toMatchObject({ status: 0, kind: "network", message: NETWORK_MESSAGE });
  });

  it("calls the unauthorized handler only for requests that carried a token", async () => {
    fakeBackend({ "GET /users/me": () => json(401, { detail: "Could not validate credentials." }) });
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    await request("/users/me").catch(() => {});
    expect(handler).not.toHaveBeenCalled();
    await request("/users/me", { token: "old" }).catch(() => {});
    expect(handler).toHaveBeenCalledTimes(1);
  });
});
