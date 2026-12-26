/**
 * Authentication state for the whole app.
 *
 * status:
 *   "restoring"    a token was found after a reload; checking it with /users/me
 *   "signedIn"     token verified, user loaded
 *   "signedOut"    no valid session (endReason says why, when there is a reason)
 *   "unavailable"  a token was found but the backend couldn't be reached to check it
 *
 * The session ends on sign-out, when the token's expiry time passes, and when
 * any authenticated request is answered with 401.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { fetchCurrentUser, logIn, registerAccount } from "@/api/auth";
import { ApiError, SERVER_MESSAGE, setUnauthorizedHandler } from "@/api/client";
import { EXPIRY_MARGIN_MS, clearSession, isExpired, loadSession, readStoredSession, saveSession } from "@/auth/tokenStorage";

export const END_REASON = { EXPIRED: "expired", SIGNED_OUT: "signedOut", REGISTERED: "registered", DELETED: "deleted" };

/** Registration worked but the automatic sign-in after it did not. */
export class AccountCreatedError extends Error {
  constructor(cause) {
    super("Your account was created, but we couldn't sign you in automatically.");
    this.name = "AccountCreatedError";
    this.cause = cause;
  }
}

const AuthContext = createContext(null);
const MAX_TIMER_MS = 2_147_483_647; // largest delay setTimeout accepts

function initialState() {
  // Only reads: React may call this twice (StrictMode), and both calls must see the
  // same stored data. Expired or malformed data is removed by an effect below.
  const { session, expired } = readStoredSession(Date.now(), { clear: false });
  // A token whose time ran out while the tab was closed or asleep still ended a session.
  const endReason = expired ? END_REASON.EXPIRED : null;
  return { status: session ? "restoring" : "signedOut", session, user: null, endReason, error: null };
}

export function AuthProvider({ children }) {
  const [state, setState] = useState(initialState);
  const [recheck, setRecheck] = useState(0);

  // Remove an expired or malformed stored session (a valid one is kept).
  useEffect(() => {
    loadSession();
  }, []);

  const endSession = useCallback((reason) => {
    clearSession();
    setState({ status: "signedOut", session: null, user: null, endReason: reason ?? null, error: null });
  }, []);

  // Any authenticated request rejected with 401 ends the session.
  useEffect(() => setUnauthorizedHandler(() => endSession(END_REASON.EXPIRED)), [endSession]);

  // After a reload: confirm the stored token is still accepted before showing private pages.
  useEffect(() => {
    if (state.status !== "restoring") return undefined;
    const controller = new AbortController();
    fetchCurrentUser(state.session.accessToken, controller.signal)
      .then((user) => setState((s) => ({ ...s, status: "signedIn", user, error: null })))
      .catch((error) => {
        if (error?.name === "AbortError") return;
        if (error instanceof ApiError && error.status === 401) endSession(END_REASON.EXPIRED);
        else setState((s) => ({ ...s, status: "unavailable", error: error?.message ?? SERVER_MESSAGE }));
      });
    return () => controller.abort();
  }, [state.status, state.session, endSession]);

  // End the session when the token expires. Timers can fire late in background
  // tabs or after sleep, so the expiry is also checked when the tab becomes visible.
  const expiresAt = state.status === "signedIn" ? state.session.expiresAt : null;
  useEffect(() => {
    if (expiresAt === null) return undefined;
    const expire = () => endSession(END_REASON.EXPIRED);
    // setTimeout overflows above ~24.8 days and would fire at once: cap the delay
    // (a capped timer re-checks and re-arms through the effect when it fires early).
    const delay = Math.max(0, expiresAt - EXPIRY_MARGIN_MS - Date.now());
    const timer = setTimeout(() => (isExpired(expiresAt) ? expire() : setRecheck((n) => n + 1)), Math.min(delay, MAX_TIMER_MS));
    const onVisible = () => {
      if (document.visibilityState === "visible" && isExpired(expiresAt)) expire();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [expiresAt, endSession, recheck]);

  const signIn = useCallback(async ({ email, password }) => {
    const token = await logIn({ email, password });
    if (typeof token?.access_token !== "string" || !Number.isFinite(token?.expires_in)) {
      throw new ApiError({ status: 0, message: SERVER_MESSAGE });
    }
    const session = { accessToken: token.access_token, expiresAt: Date.now() + token.expires_in * 1000 };
    const user = await fetchCurrentUser(session.accessToken);
    saveSession(session);
    setState({ status: "signedIn", session, user, endReason: null, error: null });
    return user;
  }, []);

  const register = useCallback(
    async ({ email, password, displayName }) => {
      await registerAccount({ email, password, displayName });
      try {
        return await signIn({ email, password });
      } catch (error) {
        throw new AccountCreatedError(error);
      }
    },
    [signIn],
  );

  const signOut = useCallback(() => endSession(END_REASON.SIGNED_OUT), [endSession]);
  const accountDeleted = useCallback(() => endSession(END_REASON.DELETED), [endSession]);
  const retry = useCallback(() => setState((s) => (s.session ? { ...s, status: "restoring", error: null } : s)), []);

  const value = useMemo(
    () => ({
      status: state.status,
      user: state.user,
      token: state.status === "signedIn" ? state.session.accessToken : null,
      endReason: state.endReason,
      error: state.error,
      signIn,
      register,
      signOut,
      accountDeleted,
      retry,
    }),
    [state, signIn, register, signOut, accountDeleted, retry],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside <AuthProvider>.");
  return context;
}
