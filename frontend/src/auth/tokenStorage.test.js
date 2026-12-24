import { describe, expect, it } from "vitest";

import { EXPIRY_MARGIN_MS, clearSession, loadSession, readStoredSession, saveSession } from "@/auth/tokenStorage";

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
      expect(readStoredSession().expired).toBe(false); // not a session, so no session ended
      expect(sessionStorage.getItem(KEY)).toBeNull();
    },
  );

  it("reports an expired session as expired, and only once", () => {
    saveSession({ accessToken: "t", expiresAt: Date.now() - 1 });
    expect(readStoredSession()).toEqual({ session: null, expired: true });
    expect(readStoredSession()).toEqual({ session: null, expired: false }); // already cleared
  });

  it("can read an expired session without clearing it", () => {
    saveSession({ accessToken: "t", expiresAt: Date.now() - 1 });
    expect(readStoredSession(Date.now(), { clear: false })).toEqual({ session: null, expired: true });
    expect(readStoredSession(Date.now(), { clear: false }).expired).toBe(true);
    expect(sessionStorage.getItem(KEY)).not.toBeNull();
  });

  it("reports a valid session as not expired", () => {
    saveSession({ accessToken: "t", expiresAt: Date.now() + 60_000 });
    expect(readStoredSession()).toMatchObject({ session: { accessToken: "t" }, expired: false });
  });
});
