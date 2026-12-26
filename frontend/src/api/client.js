/**
 * The one place that talks to the FastAPI backend.
 *
 * Every call goes through request(): it builds the URL from VITE_API_BASE_URL,
 * sends JSON, form data or a file upload, adds the Bearer token when given, and turns every
 * failure into an ApiError with a message that is safe to show to the user.
 */

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").trim().replace(/\/+$/, "");
const API_PREFIX = "/api/v1";

export const NETWORK_MESSAGE = "We couldn't reach SkillBridge. Check your connection and try again.";
export const SERVER_MESSAGE = "Something went wrong on our side. Please try again in a moment.";
export const FIELDS_MESSAGE = "Some details need fixing. Check the highlighted fields.";

export class ApiError extends Error {
  /**
   * @param {object} options
   * @param {number} options.status     HTTP status, or 0 when no response arrived
   * @param {string} options.message    safe to show to the user
   * @param {Record<string, string>} [options.fieldErrors]  field name -> message (422)
   * @param {{loc: (string|number)[], msg: string}[]} [options.issues]  every 422 problem with its full path
   * @param {"http"|"network"|"config"} [options.kind]
   */
  constructor({ status, message, fieldErrors = {}, issues = [], kind = "http" }) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
    this.issues = issues;
    this.kind = kind;
  }
}

// Called when a request that carried a token is rejected with 401 (expired,
// invalid or revoked). The auth provider registers itself here.
let unauthorizedHandler = null;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
  return () => {
    if (unauthorizedHandler === handler) unauthorizedHandler = null;
  };
}

// The free server sleeps when idle and takes up to a minute to wake. A request still
// waiting after SLOW_AFTER_MS counts as slow; listeners (the wake-up notice) hear how many are.
export const SLOW_AFTER_MS = 5000;
let slowCount = 0;
const slowListeners = new Set();

function setSlow(change) {
  slowCount = Math.max(0, slowCount + change);
  slowListeners.forEach((listener) => listener(slowCount > 0));
}

/** Subscribe to "is any request slow right now?". Returns the unsubscribe function. */
export function onSlowRequests(listener) {
  slowListeners.add(listener);
  return () => slowListeners.delete(listener);
}

/** Pydantic messages read like "Value error, Password must be…": keep the human part. */
function cleanMessage(field, message) {
  if (field === "email" && /email/i.test(message)) return "Enter a valid email address, like name@example.com.";
  return String(message).replace(/^Value error,\s*/i, "");
}

/**
 * FastAPI 422 bodies are {detail: [{loc, msg, input, …}]}. Only loc and msg are
 * kept: "input" echoes what was typed, including passwords.
 */
function fieldErrorsFrom(detail) {
  const errors = {};
  for (const item of detail) {
    const loc = Array.isArray(item?.loc) ? item.loc : [];
    const field = loc.length > 1 ? String(loc[loc.length - 1]) : "form";
    if (!errors[field] && item?.msg) errors[field] = cleanMessage(field, item.msg);
  }
  return errors;
}

function errorFrom(status, body) {
  const detail = body?.detail;
  if (status === 422 && Array.isArray(detail)) {
    // Nested forms (the profile) need the whole path, e.g. ["body", "education", 0, "end_year"].
    const issues = detail
      .filter((item) => Array.isArray(item?.loc) && item?.msg)
      .map((item) => ({ loc: item.loc, msg: String(item.msg) })); // never "input"
    return new ApiError({ status, message: FIELDS_MESSAGE, fieldErrors: fieldErrorsFrom(detail), issues });
  }
  if (status >= 500) return new ApiError({ status, message: SERVER_MESSAGE });
  if (typeof detail === "string" && detail) return new ApiError({ status, message: detail });
  if (typeof detail?.message === "string") return new ApiError({ status, message: detail.message });
  return new ApiError({ status, message: SERVER_MESSAGE });
}

async function readBody(response) {
  const type = response.headers.get("content-type") ?? "";
  if (!type.includes("application/json")) return null;
  try {
    return await response.json();
  } catch (error) {
    // Cancelled while the body was arriving: that is a cancellation, not an empty answer.
    if (error?.name === "AbortError") throw error;
    return null;
  }
}

/**
 * @param {string} path  e.g. "/auth/login" (the /api/v1 prefix is added here)
 * @param {object} [options]
 * @param {string} [options.method]
 * @param {object} [options.json]   sent as application/json
 * @param {Record<string, string>} [options.form]  sent as application/x-www-form-urlencoded
 * @param {FormData} [options.formData]  sent as multipart/form-data (file uploads)
 * @param {string} [options.token]  sent as "Authorization: Bearer …"
 * @param {AbortSignal} [options.signal]
 */
export async function request(path, { method = "GET", json, form, formData, token, signal } = {}) {
  if (!BASE_URL) {
    throw new ApiError({
      status: 0,
      kind: "config",
      message: "SkillBridge isn't configured: set VITE_API_BASE_URL (see frontend/.env.example).",
    });
  }

  const headers = { Accept: "application/json" };
  let body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form !== undefined) {
    body = new URLSearchParams(form); // fetch sets the form content type
  } else if (formData !== undefined) {
    body = formData; // fetch sets multipart/form-data with its boundary
  }
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  let slow = false;
  const slowTimer = setTimeout(() => {
    slow = true;
    setSlow(1);
  }, SLOW_AFTER_MS);
  try {
    // credentials "omit": the token travels in a header, never in cookies.
    response = await fetch(`${BASE_URL}${API_PREFIX}${path}`, { method, headers, body, signal, credentials: "omit" });
  } catch (error) {
    if (error?.name === "AbortError") throw error;
    throw new ApiError({ status: 0, kind: "network", message: NETWORK_MESSAGE });
  } finally {
    clearTimeout(slowTimer);
    if (slow) setSlow(-1);
  }

  const data = await readBody(response);
  if (response.ok) return data;

  const error = errorFrom(response.status, data);
  if (response.status === 401 && token && unauthorizedHandler) unauthorizedHandler();
  throw error;
}
