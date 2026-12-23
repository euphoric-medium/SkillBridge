/**
 * Client-side checks that mirror the backend rules (backend/app/modules/auth/schemas.py),
 * so most mistakes are caught before a request. The backend stays the authority.
 */

export const PASSWORD_MIN_LENGTH = 15;
export const PASSWORD_MAX_LENGTH = 128;
export const DISPLAY_NAME_MAX_LENGTH = 100;

const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function emailError(value) {
  const email = value.trim();
  if (!email) return "Enter your email address.";
  if (!EMAIL_SHAPE.test(email)) return "Enter a valid email address, like name@example.com.";
  return null;
}

/** The full policy, for new passwords. Spaces count: passphrases are encouraged. */
export function newPasswordError(value) {
  if (!value) return "Choose a password.";
  if (value.length < PASSWORD_MIN_LENGTH) {
    return `Password must be at least ${PASSWORD_MIN_LENGTH} characters (you have ${value.length}).`;
  }
  if (value.length > PASSWORD_MAX_LENGTH) return `Password must be at most ${PASSWORD_MAX_LENGTH} characters.`;
  return null;
}

/** Signing in only needs a password to be present; the policy is not re-checked. */
export function passwordPresentError(value) {
  return value ? null : "Enter your password.";
}

export function displayNameError(value) {
  const name = value.trim();
  if (!name) return "Enter your name.";
  if (name.length > DISPLAY_NAME_MAX_LENGTH) return `Name must be at most ${DISPLAY_NAME_MAX_LENGTH} characters.`;
  return null;
}

/** Runs each field's check; returns only the fields that have an error. */
export function validate(values, checks) {
  const errors = {};
  for (const [field, check] of Object.entries(checks)) {
    const message = check(values[field] ?? "");
    if (message) errors[field] = message;
  }
  return errors;
}

/** Only same-site paths are followed after sign-in (no "//host" or absolute URLs). */
export function safeRedirect(path, fallback = "/") {
  if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//") || path.startsWith("/\\")) {
    return fallback;
  }
  if (path.startsWith("/sign-in") || path.startsWith("/register")) return fallback;
  return path;
}
