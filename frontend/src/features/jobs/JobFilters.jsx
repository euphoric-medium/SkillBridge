import { CaretDown, CaretUp, MagnifyingGlass } from "@phosphor-icons/react";
import { useState } from "react";

import { SEARCH_MAX_LENGTH, SEARCH_MIN_LENGTH } from "@/api/jobs";
import { Button } from "@/components/Button/Button";
import { FormField } from "@/components/FormField/FormField";
import { CATEGORIES, EMPLOYMENT_TYPES, EXPERIENCE_LEVELS, FILTER_KEYS, hasFilters } from "./jobDisplay";
import styles from "./JobFilters.module.css";

function Select({ id, label, value, options, anyLabel, onChange }) {
  return (
    <div className={styles.select}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <select id={id} className={styles.control} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">{anyLabel}</option>
        {Object.entries(options).map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </div>
  );
}

/**
 * Keyword search and the filters the backend supports. Menus and the Remote box
 * apply at once; the text fields apply on Enter or Search. `query` is the applied
 * query from the URL; `onApply(changes)` merges changes into it (and resets the page).
 */
export function JobFilters({ query, onApply, onClear }) {
  // The text fields are edited locally until applied. The parent remounts this
  // component (key) when the URL changes from elsewhere, e.g. Back or Clear.
  const [text, setText] = useState({ q: query.q, location: query.location, company: query.company });
  const [error, setError] = useState(null);
  // Phones only: the filters fold away so the results stay near the top (wider screens always show them).
  const [open, setOpen] = useState(false);
  const active = FILTER_KEYS.filter((key) => query[key]).length;

  function submit(event) {
    event.preventDefault();
    const q = text.q.trim().replace(/\s+/g, " ");
    if (q && q.length < SEARCH_MIN_LENGTH) {
      setError(`Type at least ${SEARCH_MIN_LENGTH} characters to search.`);
      return;
    }
    setError(null);
    onApply({ q, location: text.location.trim(), company: text.company.trim() });
  }

  const edit = (key) => (event) => {
    setText((t) => ({ ...t, [key]: event.target.value }));
    if (key === "q" && error) setError(null);
  };

  const anything = hasFilters(query) || query.q;
  return (
    <form className={styles.filters} role="search" aria-label="Search and filter jobs" onSubmit={submit} noValidate>
      <div className={styles.searchRow}>
        <FormField
          id="job-search"
          type="search"
          label="Search jobs"
          help="Words in the job title, company or description."
          className={styles.search}
          value={text.q}
          error={error}
          maxLength={SEARCH_MAX_LENGTH}
          autoComplete="off"
          onChange={edit("q")}
        />
        <Button type="submit" variant="primary" icon={MagnifyingGlass} className={styles.submit}>
          Search
        </Button>
      </div>

      <Button
        variant="secondary"
        icon={open ? CaretUp : CaretDown}
        className={styles.toggle}
        aria-expanded={open}
        aria-controls="job-filters"
        onClick={() => setOpen(!open)}
      >
        {active ? `Filters (${active} on)` : "Filters"}
      </Button>

      <fieldset id="job-filters" className={`${styles.grid} ${open ? "" : styles.folded}`}>
        <legend className="visually-hidden">Filters</legend>
        <Select
          id="filter-category"
          label="Category"
          anyLabel="Any category"
          value={query.category}
          options={CATEGORIES}
          onChange={(category) => onApply({ category })}
        />
        <Select
          id="filter-level"
          label="Experience level"
          anyLabel="Any level"
          value={query.experience_level}
          options={EXPERIENCE_LEVELS}
          onChange={(experience_level) => onApply({ experience_level })}
        />
        <Select
          id="filter-type"
          label="Employment type"
          anyLabel="Any type"
          value={query.employment_type}
          options={EMPLOYMENT_TYPES}
          onChange={(employment_type) => onApply({ employment_type })}
        />
        <FormField
          id="filter-location"
          label="Location"
          help="A city or state. Press Enter to apply."
          value={text.location}
          maxLength={100}
          autoComplete="off"
          onChange={edit("location")}
        />
        <FormField
          id="filter-company"
          label="Company"
          help="Press Enter to apply."
          value={text.company}
          maxLength={200}
          autoComplete="off"
          onChange={edit("company")}
        />
        <div className={styles.check}>
          <input
            id="filter-remote"
            type="checkbox"
            checked={query.remote === "true"}
            onChange={(event) => onApply({ remote: event.target.checked ? "true" : "" })}
          />
          <label htmlFor="filter-remote">Remote only (open to candidates in India)</label>
        </div>
      </fieldset>

      {anything && (
        <Button variant="quiet" className={styles.clear} onClick={onClear}>
          Clear search and filters
        </Button>
      )}
    </form>
  );
}
