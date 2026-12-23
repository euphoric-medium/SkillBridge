import { describe, expect, it } from "vitest";

import { EXPIRY_MARGIN_MS, clearSession, loadSession, saveSession } from "@/auth/tokenStorage";

const KEY = "skillbridge.session";

describe("token storage", () => {
  it("keeps the session in sessionStorage only", () => {
    saveSession({ accessToken: "t", expiresAt: Date.now() + 60_000 });
    expect(loadSession()).toMatchObject({ accessToken: "t" });
    expect(localStorage.length).toBe(0);
    clearSession();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it("drops an expired session, including one inside the safety margin", () => {
    saveSession({ accessToken: "t", expiresAt: Date.now() + EXPIRY_MARGIN_MS - 1 });
    expect(loadSession()).toBeNull();
    expect(sessionStorage.getItem(KEY)).toBeNull();
  });

  it.each(["not json", "{}", '{"accessToken":"","expiresAt":9e15}', '{"accessToken":"t","expiresAt":"soon"}'])(
    "drops malformed data: %s",
    (raw) => {
      sessionStorage.setItem(KEY, raw);
      expect(loadSession()).toBeNull();
      expect(sessionStorage.getItem(KEY)).toBeNull();
    },
  );
});
