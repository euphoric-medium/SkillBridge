/** Job catalogue endpoints (contract: backend/app/modules/jobs/router.py and schemas.py). */

import { request } from "@/api/client";

export const JOBS_PAGE_SIZE = 10;
/** The backend rejects shorter keyword searches (422). */
export const SEARCH_MIN_LENGTH = 2;
export const SEARCH_MAX_LENGTH = 200;

/**
 * GET /jobs, or GET /jobs/search when there are keywords. `query` holds q, the
 * filters (location, remote, experience_level, employment_type, category, company)
 * and page; empty values are left out. Answers {items, total, page, page_size, pages}.
 */
export function listJobs(token, query, signal) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === "") continue;
    if (key === "page" && Number(value) <= 1) continue; // the backend's default
    params.set(key, String(value));
  }
  params.set("page_size", String(JOBS_PAGE_SIZE));
  const path = query.q ? "/jobs/search" : "/jobs";
  return request(`${path}?${params}`, { token, signal });
}

/** GET /jobs/{id}: 404 when missing or no longer active, 422 for a malformed id. */
export function getJob(token, id, signal) {
  return request(`/jobs/${encodeURIComponent(id)}`, { token, signal });
}
