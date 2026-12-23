/**
 * Where the access token lives between page loads.
 *
 * sessionStorage, by decision: it survives a reload, is cleared when the tab
 * closes, is not shared with other tabs and is never sent automatically with
 * requests (so no CSRF exposure). Like any script-readable storage it is exposed
 * to XSS, so the app never renders untrusted HTML, tokens expire (30 minutes by
 * default) and any 401 clears the session. Nothing else is stored: user details
 * are fetched again from /users/me.
 */

const KEY = "skillbridge.session";
// Treat a token as expired slightly early, so a request never leaves with a token
// that dies in flight.
export const EXPIRY_MARGIN_MS = 10_000;

export function saveSession({ accessToken, expiresAt }) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ accessToken, expiresAt }));
  } catch {
    // Storage can be unavailable (privacy modes): the session then lasts until reload.
  }
}

export function clearSession() {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    // nothing stored
  }
}

export function isExpired(expiresAt, now = Date.now()) {
  return now >= expiresAt - EXPIRY_MARGIN_MS;
}

/** The stored session, or null when missing, malformed or expired (which also clears it). */
export function loadSession(now = Date.now()) {
  let session;
  try {
    session = JSON.parse(sessionStorage.getItem(KEY) ?? "null");
  } catch {
    session = null;
  }
  const valid =
    session &&
    typeof session.accessToken === "string" &&
    session.accessToken.length > 0 &&
    Number.isFinite(session.expiresAt) &&
    !isExpired(session.expiresAt, now);
  if (!valid) {
    clearSession(); // drops malformed or expired data; harmless when nothing is stored
    return null;
  }
  return { accessToken: session.accessToken, expiresAt: session.expiresAt };
}
