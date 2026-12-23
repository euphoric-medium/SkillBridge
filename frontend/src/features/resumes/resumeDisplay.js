/** How resume data is worded on screen: status labels, sizes and dates. */

import { CheckCircle, CircleNotch, Clock, XCircle } from "@phosphor-icons/react";

import { STATUS } from "@/api/resumes";

const STATUS_DISPLAY = {
  [STATUS.UPLOADED]: { icon: Clock, label: "Waiting to be read", tone: "neutral" },
  [STATUS.PROCESSING]: { icon: CircleNotch, label: "Reading…", tone: "neutral", spinning: true },
  [STATUS.EXTRACTED]: { icon: CheckCircle, label: "Ready", tone: "success" },
  [STATUS.FAILED]: { icon: XCircle, label: "Couldn't read file", tone: "danger" },
};

export function statusDisplay(status) {
  return STATUS_DISPLAY[status] ?? { icon: Clock, label: "Unknown status", tone: "neutral" };
}

/** The latest profile revision's state, once the resume has been read (FR-RES-06). */
export function profileLabel(resume) {
  if (resume.status !== STATUS.EXTRACTED) return null;
  return resume.profile_status === "confirmed" ? "Profile confirmed" : "Profile not reviewed yet";
}

export function fileTypeLabel(type) {
  return type === "docx" ? "DOCX" : type === "pdf" ? "PDF" : String(type).toUpperCase();
}

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} bytes`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const DATE = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });
const DATE_TIME = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

function format(formatter, value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : formatter.format(date);
}

export const formatDate = (value) => format(DATE, value);
export const formatDateTime = (value) => format(DATE_TIME, value);
