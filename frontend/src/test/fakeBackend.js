import { vi } from "vitest";

export const USER = {
  id: "7f1c1e8e-3c55-4b5e-9a39-2b8f3c1d9a10",
  email: "asha.dev@example.com",
  display_name: "Asha",
  is_active: true,
  created_at: "2026-12-20T09:30:00Z",
};

export function json(status, body) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

/**
 * Replaces fetch with a fake FastAPI. `routes` maps "METHOD /path" (without
 * /api/v1) to a function (init, url) => Response | Promise<Response>; `url` is a
 * URL, for handlers that read the query string.
 */
export function fakeBackend(routes) {
  const fetchMock = vi.fn(async (url, init = {}) => {
    const { pathname } = new URL(url);
    const key = `${init.method ?? "GET"} ${pathname.replace(/^\/api\/v1/, "")}`;
    const handler = routes[key];
    return handler ? handler(init, new URL(url)) : json(404, { detail: "Not Found" });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export const okLogin = (expiresIn = 1800) => () =>
  json(200, { access_token: "token-abc", token_type: "bearer", expires_in: expiresIn });

export const okMe = (init) =>
  init.headers?.Authorization === "Bearer token-abc" ? json(200, USER) : json(401, { detail: "Could not validate credentials." });
