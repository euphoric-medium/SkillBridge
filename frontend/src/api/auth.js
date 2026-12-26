/** Auth and account endpoints (contracts: backend/app/modules/auth/router.py, users/router.py). */

import { request } from "@/api/client";

/** POST /auth/register: JSON body; answers 201 with the new user (no token). */
export function registerAccount({ email, password, displayName }) {
  return request("/auth/register", {
    method: "POST",
    json: { email, password, display_name: displayName },
  });
}

/** POST /auth/login: OAuth2 password form; the email goes in "username". */
export function logIn({ email, password }) {
  return request("/auth/login", { method: "POST", form: { username: email, password } });
}

/** DELETE /users/me: deletes the account and all its data; the password is asked again (403 if wrong). */
export function deleteAccount(token, password) {
  return request("/users/me", { method: "DELETE", json: { password }, token });
}

/** GET /users/me: the signed-in user; 401 when the token is missing, invalid or expired. */
export function fetchCurrentUser(token, signal) {
  return request("/users/me", { token, signal });
}
