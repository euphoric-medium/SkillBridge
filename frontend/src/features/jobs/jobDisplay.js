/**
 * How job data is worded on screen, and how the catalogue's search and filters
 * live in the URL (so Back, reloads and links keep them).
 */

import { formatDate } from "@/features/resumes/resumeDisplay";

// Values and order from the backend enums (jobs/models.py).
export const CATEGORIES = {
  software_development: "Software development",
  backend_development: "Backend development",
  frontend_development: "Frontend development",
  data_analytics_engineering: "Data analytics and engineering",
  ai_ml: "AI and machine learning",
  cloud_devops: "Cloud and DevOps",
  cybersecurity: "Cybersecurity",
};

export const EXPERIENCE_LEVELS = {
  internship: "Internship",
  fresher: "Fresher (new graduate)",
  entry_level: "Entry level (0–2 years)",
};

export const EMPLOYMENT_TYPES = {
  internship: "Internship",
  full_time: "Full-time",
  part_time: "Part-time",
  contract: "Contract",
};

const label = (labels, value) => labels[value] ?? String(value ?? "").replace(/_/g, " ");
export const categoryLabel = (value) => label(CATEGORIES, value);
export const experienceLabel = (value) => label(EXPERIENCE_LEVELS, value);
export const employmentLabel = (value) => label(EMPLOYMENT_TYPES, value);

/** "Bengaluru, Karnataka", "Remote", or both when a listing has an office and allows remote work. */
export function placeLabel(job) {
  if (job.is_remote && job.location) return `${job.location} · Remote`;
  if (job.is_remote) return "Remote";
  return job.location ?? "Location not given";
}

/** "Posted today", "Posted 3 days ago", then the date once it's over a fortnight old. */
export function postedLabel(postedAt, now = new Date()) {
  if (!postedAt) return null;
  const posted = new Date(postedAt);
  if (Number.isNaN(posted.getTime())) return null;
  const days = Math.floor((now - posted) / 86_400_000);
  if (days <= 0) return "Posted today";
  if (days === 1) return "Posted yesterday";
  if (days < 15) return `Posted ${days} days ago`;
  return `Posted ${formatDate(postedAt)}`;
}

// The sample seed marks every description; the page says it in its own note instead.
const SAMPLE_PREFIX = /^\s*\[Sample listing[^\]]*\]\s*/i;

/**
 * The plain-text description as blocks for rendering: paragraphs, and lists where
 * lines start with "-", "*" or "•". Never HTML.
 */
export function descriptionBlocks(job) {
  const text = job.is_sample ? job.description.replace(SAMPLE_PREFIX, "") : job.description;
  return text
    .replace(/\r\n?/g, "\n")
    .split(/\n\s*\n/)
    .map((block) => block.split("\n").map((line) => line.trim()).filter(Boolean))
    .filter((lines) => lines.length > 0)
    .map((lines) => {
      const bullet = /^[-*•]\s+/;
      if (lines.every((line) => bullet.test(line))) return { type: "list", items: lines.map((l) => l.replace(bullet, "")) };
      return { type: "paragraph", text: lines.join(" ") };
    });
}

// ---------- URL state ----------

export const FILTER_KEYS = ["category", "experience_level", "employment_type", "location", "company", "remote"];

/** The catalogue query from the URL. Unknown menu values are dropped rather than sent. */
export function queryFromParams(params) {
  const pick = (key, allowed) => {
    const value = params.get(key);
    return value && (!allowed || value in allowed) ? value : "";
  };
  const page = Number.parseInt(params.get("page") ?? "1", 10);
  return {
    q: (params.get("q") ?? "").trim(),
    category: pick("category", CATEGORIES),
    experience_level: pick("experience_level", EXPERIENCE_LEVELS),
    employment_type: pick("employment_type", EMPLOYMENT_TYPES),
    location: (params.get("location") ?? "").trim(),
    company: (params.get("company") ?? "").trim(),
    remote: params.get("remote") === "true" ? "true" : "",
    page: Number.isFinite(page) && page > 1 ? page : 1,
  };
}

/** URL params for a query: only the values that are set, and page only past page 1. */
export function paramsFromQuery(query) {
  const params = new URLSearchParams();
  for (const key of ["q", ...FILTER_KEYS]) if (query[key]) params.set(key, query[key]);
  if (query.page > 1) params.set("page", String(query.page));
  return params;
}

export const hasFilters = (query) => FILTER_KEYS.some((key) => query[key]);
