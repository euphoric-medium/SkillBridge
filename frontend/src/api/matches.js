/** Matching endpoints (contract: backend/app/modules/matching/router.py and schemas.py). */

import { ApiError, request } from "@/api/client";

export const RESULTS_PAGE_SIZE = 20;
export const RUN_STATUS = { PENDING: "pending", PROCESSING: "processing", COMPLETED: "completed", FAILED: "failed" };

/**
 * POST /matches: ranks every active job against the resume's confirmed profile.
 * It answers only when the run has finished, which takes a minute or two the first
 * time the backend loads its model. Answers the run with its first page of results.
 * 409: profile not confirmed (or resume not read); 422: nothing in the profile to match.
 */
export async function startMatch(token, resumeId) {
  try {
    return await request("/matches", { method: "POST", json: { resume_id: resumeId }, token });
  } catch (error) {
    // The client hides 5xx details; for a failed run, say what happened in plain words.
    if (error instanceof ApiError && error.status === 503) {
      throw new ApiError({ status: 503, message: "The matching model isn't available right now. Try again in a few minutes." });
    }
    if (error instanceof ApiError && error.status >= 500) {
      throw new ApiError({ status: error.status, message: "The matching run failed, and no results were saved. Try again in a moment." });
    }
    throw error;
  }
}

/** GET /matches/{id}: the run and one page of its ranked results. 404 when it isn't yours. */
export function getMatchRun(token, runId, page = 1, signal) {
  const params = new URLSearchParams({ page_size: String(RESULTS_PAGE_SIZE) });
  if (page > 1) params.set("page", String(page));
  return request(`/matches/${encodeURIComponent(runId)}?${params}`, { token, signal });
}

export const HISTORY_PAGE_SIZE = 20;

/** GET /matches: one page of your runs, newest first, without their results. */
export function listMatchRuns(token, signal, page = 1) {
  const params = new URLSearchParams({ page_size: String(HISTORY_PAGE_SIZE) });
  if (page > 1) params.set("page", String(page));
  return request(`/matches?${params}`, { token, signal });
}
