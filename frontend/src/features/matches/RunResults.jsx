import { Link } from "react-router";

import { RUN_STATUS } from "@/api/matches";
import { Banner } from "@/components/Banner/Banner";
import { Pagination } from "@/components/Pagination/Pagination";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { cx } from "@/lib/cx";
import { MatchRow } from "./MatchRow";
import { SCORE_HELP, qualityMessage } from "./matchDisplay";
import styles from "./RunResults.module.css";

/** Versions and the time of a run, as a margin note (S6). `withTime`: off where the time is shown already. */
export function RunNote({ run, withTime = true, className }) {
  return (
    <p className={cx(styles.note, className)}>
      profile revision {run.profile_revision_number} · file {run.resume_file_hash_prefix} · {run.embedding_model_version} ·{" "}
      {run.ranking_algorithm_version} · {run.skills_algorithm_version}
      {withTime && (
        <>
          {" · "}
          <time dateTime={run.completed_at ?? run.created_at}>{formatDateTime(run.completed_at ?? run.created_at)}</time>
        </>
      )}
    </p>
  );
}

/** The shape of a run while it loads; `label` is announced. */
export function RunSkeleton({ label }) {
  return (
    <div aria-busy="true">
      <span className="visually-hidden" role="status">
        {label}
      </span>
      <div className={styles.skeleton} aria-hidden="true">
        <span className={styles.barTitle} />
        <span className={styles.barMeta} />
        {[0, 1, 2].map((key) => (
          <span key={key} className={styles.barRow} />
        ))}
      </div>
    </div>
  );
}

/** How close the run's best matches are (backend quality-1), above the list. Nothing for older responses. */
function Quality({ run }) {
  const quality = run.match_quality;
  const message = qualityMessage(quality, run.results.total);
  if (!message) return null;
  if (message.kind === "strong") return <p className={styles.quality}>{message.text}</p>;
  return (
    <Banner className={styles.qualityBanner}>
      <p className={styles.qualityTitle}>{message.title}</p>
      <p>
        {message.text}
        {quality.has_unconfirmed_suggestions && (
          <>
            {" "}
            Some skills were suggested from your resume but not accepted, so they aren&rsquo;t counted.{" "}
            <Link to={`/resumes/${run.resume_id}/profile`}>Review your profile</Link>
          </>
        )}
      </p>
    </Banner>
  );
}

/**
 * A run's stored ranking, exactly as the backend returns it.
 * `path`: this run's own page (/matches/… or /history/…), so a job opened from a row can link back.
 */
export function RunResults({ run, path, page, onPage, dimmed = false }) {
  const { results } = run;
  if (run.status !== RUN_STATUS.COMPLETED) {
    return (
      <p className={styles.text}>
        {run.status === RUN_STATUS.FAILED
          ? `This run failed${run.failure_message ? `: ${run.failure_message}` : "."} No results were saved.`
          : "This run hasn't finished yet, so it has no results to show."}
      </p>
    );
  }
  if (results.total === 0) {
    return (
      <div className={styles.empty}>
        <h3 className={styles.emptyTitle}>No jobs were ranked</h3>
        <p className={styles.text}>
          There were no open listings in scope when this run was made. <Link to="/jobs">Browse jobs</Link> to see
          what&rsquo;s open now.
        </p>
      </div>
    );
  }
  const from = `${path}${page > 1 ? `?page=${page}` : ""}`;
  const first = (results.page - 1) * results.page_size + 1;
  return (
    <section className={cx(styles.results, dimmed && styles.dimmed)} aria-labelledby="results-heading" aria-busy={dimmed || undefined}>
      <h2 id="results-heading" className={styles.resultsTitle}>
        {results.total} {results.total === 1 ? "job" : "jobs"} ranked
        {results.pages > 1 && (
          <>
            {" "}
            <span className={styles.range}>· showing {first}–{first + results.items.length - 1}</span>
          </>
        )}
      </h2>
      <Quality run={run} />
      <p className={styles.meaning}>{SCORE_HELP}</p>
      {/* Exactly the backend's order: ranks are never re-sorted here. */}
      <ol className={styles.list} aria-label="Ranked jobs">
        {results.items.map((result) => (
          <MatchRow key={`${result.rank}-${result.job.id}`} result={result} resumeId={run.resume_id} from={from} />
        ))}
      </ol>
      <Pagination page={results.page} pages={results.pages} onPage={onPage} />
    </section>
  );
}
