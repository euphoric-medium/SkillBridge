/**
 * Turns the backend's 422 issues for a profile save into messages keyed by where
 * they belong in the form:
 *   "experience.<key>.start_date"  a field of an entry
 *   "education.<key>"              the entry as a whole ("Enter the institution or the degree.")
 *   "skills.<lower-cased name>"    one skill
 *   "personal.email", "summary", "form"
 * The backend reports list positions; they are turned into the draft's own entry keys
 * and skill names here, so a message stays on its entry when others are removed.
 */

const YEAR = "Enter a year, like 2024.";
const END_YEAR = 'Enter a year, like 2025, or "Present", or "Expected 2026".';
const DATE = 'Use a date like "Jun 2024", "06/2024", "2024" or "Present".';

const PATTERN_HELP = {
  start_year: YEAR,
  end_year: END_YEAR,
  year: YEAR,
  phone: "Enter a phone number of 7 to 20 digits, like +91 98765 43210.",
};

/** Entry-level messages that are really about one field. */
const FIELD_RULES = [
  [/^end_year must not be before start_year/i, "end_year", "The end year can't be before the start year."],
  [/^start_date is not a recognised date/i, "start_date", DATE],
  [/^end_date is not a recognised date/i, "end_date", DATE],
  [/^end_date must not be before start_date/i, "end_date", "The end date can't be before the start date."],
];

const LINK_FIELDS = new Set(["linkedin", "github", "other_links", "links"]);

function friendly(field, raw) {
  const msg = raw.replace(/^Value error,\s*/i, "");
  if (/^String should match pattern/i.test(msg)) return PATTERN_HELP[field] ?? "This isn't in a format we recognise.";
  if (/valid email/i.test(msg)) return "Enter a valid email address, like name@example.com.";
  let m = msg.match(/^String should have at most (\d+) characters?/i);
  if (m) return `Keep this to ${m[1]} characters or fewer.`;
  if (/^String should have at least/i.test(msg)) {
    return LINK_FIELDS.has(field) ? "Enter a full link, like https://github.com/yourname." : "This can't be empty.";
  }
  m = msg.match(/^List should have at most (\d+) items?/i);
  if (m) return `You can list at most ${m[1]} here.`;
  if (/^Unknown entry id/i.test(msg) || /appears twice/i.test(msg)) {
    return "This entry no longer matches the saved profile. Reload the page and make the change again.";
  }
  return msg;
}

const ENTRY_SECTIONS = new Set(["education", "experience", "projects", "certifications"]);

export function profileErrors(issues = [], draft) {
  const errors = {};
  const put = (key, message) => {
    if (!errors[key]) errors[key] = message;
  };
  for (const { loc, msg } of issues) {
    const path = loc[0] === "body" ? loc.slice(1) : loc;
    const [section, second, third] = path;
    if (ENTRY_SECTIONS.has(section) && Number.isInteger(second) && draft?.[section]?.[second]) {
      const entry = draft[section][second].key;
      if (third === undefined || third === "id") {
        const rule = FIELD_RULES.find(([pattern]) => pattern.test(msg.replace(/^Value error,\s*/i, "")));
        if (rule) put(`${section}.${entry}.${rule[1]}`, rule[2]);
        else put(`${section}.${entry}`, friendly("", msg));
      } else {
        put(`${section}.${entry}.${third}`, friendly(String(third), msg));
      }
    } else if (section === "skills" && Number.isInteger(second) && draft?.skills?.[second]) {
      put(`skills.${draft.skills[second].name.toLowerCase()}`, friendly("name", msg));
    } else if (section === "personal" && second !== undefined) {
      put(`personal.${second}`, friendly(String(second), msg));
    } else if (section === "summary" || section === "skills" || ENTRY_SECTIONS.has(section)) {
      put(section, friendly(section, msg));
    } else {
      put("form", friendly("", msg));
    }
  }
  return errors;
}

/** Errors that belong to one entry: {field: message, entry: message}. */
export function entryErrors(errors, section, key) {
  const prefix = `${section}.${key}`;
  const result = {};
  for (const [path, message] of Object.entries(errors)) {
    if (path === prefix) result.entry = message;
    else if (path.startsWith(`${prefix}.`)) result[path.slice(prefix.length + 1)] = message;
  }
  return result;
}
