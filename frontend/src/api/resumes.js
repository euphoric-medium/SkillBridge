/** Resume endpoints (contract: backend/app/modules/resumes/router.py and schemas.py). */

import { ApiError, request } from "@/api/client";

// The backend's limit is RESUME_MAX_SIZE_MB (5 by default). It isn't exposed by the
// API, so it is repeated here to catch big files before they are sent. The server
// still has the final say: its 413 is turned into the same message below.
export const RESUME_MAX_SIZE_MB = 5;
export const RESUME_MAX_SIZE_BYTES = RESUME_MAX_SIZE_MB * 1024 * 1024;
export const ACCEPT = ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

const TOO_LARGE = `This file is larger than the ${RESUME_MAX_SIZE_MB} MB limit. Upload a smaller PDF or DOCX file.`;
const WRONG_TYPE = "Only PDF (.pdf) and Word (.docx) files can be uploaded.";

/** Statuses from the backend (FR-EXT-03): uploaded -> processing -> extracted | failed. */
export const STATUS = { UPLOADED: "uploaded", PROCESSING: "processing", EXTRACTED: "extracted", FAILED: "failed" };

export function isInProgress(resume) {
  return resume.status === STATUS.UPLOADED || resume.status === STATUS.PROCESSING;
}

/**
 * The same first checks the backend makes, so an obviously wrong file isn't sent.
 * Returns a message to show, or null. The content itself is only checked by the server.
 */
export function checkResumeFile(file) {
  if (!/\.(pdf|docx)$/i.test(file.name)) return WRONG_TYPE;
  if (file.size === 0) return "This file is empty.";
  if (file.size > RESUME_MAX_SIZE_BYTES) return TOO_LARGE;
  return null;
}

/** POST /resumes: multipart, field "file"; 201 with the new resume (status "uploaded"). */
export async function uploadResume(token, file, signal) {
  const formData = new FormData();
  formData.append("file", file, file.name);
  try {
    return await request("/resumes", { method: "POST", formData, token, signal });
  } catch (error) {
    // A proxy in front of the API rejects big uploads with its own HTML page, which
    // has no message to show: every 413 means the same thing to the candidate.
    if (error instanceof ApiError && error.status === 413) throw new ApiError({ status: 413, message: TOO_LARGE });
    if (error instanceof ApiError && error.status === 422) throw new ApiError({ status: 422, message: WRONG_TYPE });
    throw error;
  }
}

/** GET /resumes: the signed-in user's resumes, newest first. */
export function listResumes(token, signal) {
  return request("/resumes", { token, signal });
}

/** GET /resumes/{id}: 404 when it doesn't exist or belongs to someone else. */
export function getResume(token, id, signal) {
  return request(`/resumes/${encodeURIComponent(id)}`, { token, signal });
}

/** DELETE /resumes/{id}: 204. Also removes its profile revisions and matching runs. */
export function deleteResume(token, id) {
  return request(`/resumes/${encodeURIComponent(id)}`, { method: "DELETE", token });
}
