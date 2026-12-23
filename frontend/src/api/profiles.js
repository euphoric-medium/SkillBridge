/** Profile review endpoints (contract: backend/app/modules/profiles/router.py and schemas.py). */

import { request } from "@/api/client";

const base = (resumeId) => `/resumes/${encodeURIComponent(resumeId)}/profile`;

/** GET: the latest revision. 404 not yours or missing; 409 the resume isn't read yet. */
export function getProfile(token, resumeId, signal) {
  return request(base(resumeId), { token, signal });
}

/**
 * PUT: the whole edited profile as a new revision. `update` must carry base_revision.
 * Answers 201 with the new revision, or 200 with the same one when nothing changed;
 * 409 when another save happened in between; 422 with field paths for invalid edits.
 */
export function saveProfile(token, resumeId, update) {
  return request(base(resumeId), { method: "PUT", json: update, token });
}

/** POST /confirm: the revision must be the latest (409 otherwise). Confirming twice is harmless. */
export function confirmProfile(token, resumeId, revisionNumber) {
  return request(`${base(resumeId)}/confirm`, { method: "POST", json: { revision_number: revisionNumber }, token });
}
