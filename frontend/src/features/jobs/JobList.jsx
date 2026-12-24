import { CaretLeft, CaretRight } from "@phosphor-icons/react";
import { Link } from "react-router";

import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { categoryLabel, employmentLabel, experienceLabel, hasFilters, placeLabel, postedLabel } from "./jobDisplay";
import styles from "./JobList.module.css";

const SKILLS_SHOWN = 4;

function JobRow({ job, from }) {
  const skills = job.required_skills.slice(0, SKILLS_SHOWN);
  const more = job.required_skills.length - skills.length;
  const posted = postedLabel(job.posted_at);
  return (
    <li className={styles.row}>
      <div className={styles.main}>
        <h3 className={styles.title}>
          <Link to={`/jobs/${job.id}`} state={{ from }} className={styles.link}>
            {job.title}
          </Link>
        </h3>
        <p className={styles.meta}>
          <span className={styles.company}>{job.company_name}</span> · {placeLabel(job)}
        </p>
        <p className={styles.facts}>
          {experienceLabel(job.experience_level)} · {employmentLabel(job.employment_type)} · {categoryLabel(job.category)}
        </p>
        {skills.length > 0 && (
          <p className={styles.skills}>
            <span className={styles.skillsLabel}>Requires:</span> {skills.join(", ")}
            {more > 0 && <span className={styles.more}> and {more} more</span>}
          </p>
        )}
      </div>
      <div className={styles.side}>
        {job.is_sample && <span className={styles.sample}>Sample listing</span>}
        {posted && (
          <time className={styles.date} dateTime={job.posted_at}>
            {posted}
          </time>
        )}
      </div>
    </li>
  );
}

/** Previous / Page n of m / Next. Hidden when everything fits on one page. */
function Pagination({ page, pages, onPage }) {
  if (pages <= 1) return null;
  return (
    <nav className={styles.pagination} aria-label="Pages of results">
      <Button variant="secondary" icon={CaretLeft} disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </Button>
      <p className={styles.pageNote} aria-live="polite">
        Page {page} of {pages}
      </p>
      <Button variant="secondary" disabled={page >= pages} onClick={() => onPage(page + 1)} className={styles.next}>
        Next
        <CaretRight size={20} aria-hidden="true" />
      </Button>
    </nav>
  );
}

/** The ruled list of jobs (S3) with its loading, error and empty states. */
export function JobList({ status, data, error, query, from, onRetry, onClear, onPage }) {
  if (status === "loading") {
    // The results heading above announces "Loading jobs…"; these rows are only its shape.
    return (
      <div className={styles.skeleton} aria-busy="true">
        {[0, 1, 2, 3].map((key) => (
          <div key={key} className={styles.skeletonRow} aria-hidden="true">
            <span className={styles.barTitle} />
            <span className={styles.barMeta} />
            <span className={styles.barFacts} />
          </div>
        ))}
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className={styles.state}>
        <Banner tone="danger">We couldn&rsquo;t load jobs. {error}</Banner>
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }

  if (data.total === 0) {
    const narrowed = Boolean(query.q) || hasFilters(query);
    return (
      <div className={styles.empty}>
        <h3 className={styles.emptyTitle}>{narrowed ? "No jobs match these filters" : "No jobs right now"}</h3>
        <p className={styles.emptyText}>
          {narrowed
            ? "Try fewer words, a wider location, or remove a filter or two."
            : "There are no open listings at the moment. Check back soon."}
        </p>
        {narrowed && (
          <Button variant="secondary" className={styles.emptyAction} onClick={onClear}>
            Clear search and filters
          </Button>
        )}
      </div>
    );
  }

  // Past the last page (an old link, or jobs closed meanwhile): offer the way back.
  if (data.items.length === 0) {
    return (
      <div className={styles.empty}>
        <h3 className={styles.emptyTitle}>This page is empty</h3>
        <p className={styles.emptyText}>There are fewer results than before.</p>
        <Button variant="secondary" className={styles.emptyAction} onClick={() => onPage(1)}>
          Go to the first page
        </Button>
      </div>
    );
  }

  return (
    <>
      <ul className={styles.list} aria-label="Jobs">
        {data.items.map((job) => (
          <JobRow key={job.id} job={job} from={from} />
        ))}
      </ul>
      <Pagination page={data.page} pages={data.pages} onPage={onPage} />
    </>
  );
}
