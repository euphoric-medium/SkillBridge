import { useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";

import { RUN_STATUS } from "@/api/matches";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { MatchAction } from "@/features/matches/MatchAction";
import { RunNote, RunResults, RunSkeleton } from "@/features/matches/RunResults";
import { useMatches } from "@/features/matches/useMatches";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./MatchesPage.module.css";

/** Notes about the run: provisional, out of date, or a newer run that failed or is unfinished. */
function RunNotices({ run, current, newer, onReload }) {
  const notices = [];
  if (!run.profile_confirmed) {
    notices.push(
      <Banner key="provisional" tone="warning" className={styles.banner}>
        Provisional: these results come from a profile you hadn&rsquo;t confirmed.{" "}
        <Link to={`/resumes/${run.resume_id}/profile`}>Review and confirm your profile</Link>
      </Banner>,
    );
  }
  if (current && current.revision_number !== run.profile_revision_number) {
    notices.push(
      <Banner key="stale" tone="info" className={styles.banner}>
        Your profile has changed since these matches were made (revision {run.profile_revision_number} then,
        revision {current.revision_number} now).{" "}
        {current.status === "confirmed" ? (
          "Find your matches again to rank jobs on the new version."
        ) : (
          <>
            <Link to={`/resumes/${run.resume_id}/profile`}>Confirm the new version</Link>, then find your matches again.
          </>
        )}
      </Banner>,
    );
  }
  if (newer?.status === RUN_STATUS.FAILED) {
    notices.push(
      <Banner key="failed" tone="warning" className={styles.banner}>
        Your latest matching run, started {formatDateTime(newer.created_at)}, failed
        {newer.failure_message ? `: ${newer.failure_message}` : "."} These are the results of the run before it.
      </Banner>,
    );
  } else if (newer && newer.status !== RUN_STATUS.COMPLETED) {
    notices.push(
      <Banner key="running" tone="info" className={styles.banner}>
        A matching run started {formatDateTime(newer.created_at)} hasn&rsquo;t finished yet.{" "}
        <button type="button" className={styles.inlineButton} onClick={onReload}>
          Check again
        </button>
      </Banner>,
    );
  }
  return notices;
}

/** /matches (the latest run) and /matches/:runId (one run): ranked jobs and why they match. */
export default function MatchesPage() {
  const { runId } = useParams();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const page = Math.max(1, Number.parseInt(params.get("page") ?? "1", 10) || 1);
  const { status, run, newer, resumes, current, error, reload } = useMatches(runId, page);
  const [busy, setBusy] = useState(false);
  useDocumentTitle(run ? `Matches for ${run.resume_filename}` : status === "notFound" ? "Results not found" : "Matches");

  const done = (finished) => {
    if (finished.id === runId) reload();
    else navigate(`/matches/${finished.id}`);
  };

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <header className={styles.head}>
          <h1 className={styles.title}>{run ? `Matches for ${run.resume_filename}` : "Matches"}</h1>
          {run && <RunNote run={run} />}
          <p className={styles.links}>
            <Link to="/jobs">Browse all jobs</Link>
            {run && <Link to={`/resumes/${run.resume_id}/profile`}>Edit the profile used</Link>}
          </p>
        </header>

        {status === "loading" && <RunSkeleton label="Loading your matches…" />}

        {status === "notFound" && (
          <>
            <h2 className={styles.subTitle}>Results not found</h2>
            <p className={styles.text}>
              These results may have been deleted with their resume, or the link is wrong.{" "}
              <Link to="/matches">See your latest matches</Link>
            </p>
          </>
        )}

        {status === "error" && (
          <div className={styles.state}>
            <Banner tone="danger">We couldn&rsquo;t load your matches. {error}</Banner>
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          </div>
        )}

        {status === "ready" && (
          <>
            {run && <RunNotices run={run} current={current} newer={newer} onReload={reload} />}

            <section className={styles.actionBlock} aria-labelledby="action-heading">
              <h2 id="action-heading" className={styles.actionTitle}>
                {run ? "Update your matches" : "No matches yet"}
              </h2>
              {!run && (
                <p className={styles.text}>
                  SkillBridge ranks every open job against your confirmed profile and shows why each one matches.
                </p>
              )}
              <MatchAction
                key={run?.resume_id ?? "none"}
                resumes={resumes}
                preferredResumeId={run?.resume_id}
                label={run ? "Find my matches again" : "Find my matches"}
                onBusy={setBusy}
                onDone={done}
              />
            </section>

            {run && (
              <RunResults
                run={run}
                path={`/matches/${run.id}`}
                page={page}
                dimmed={busy}
                onPage={(next) => {
                  setParams(next > 1 ? { page: String(next) } : {});
                  window.scrollTo?.({ top: 0 });
                }}
              />
            )}
          </>
        )}
      </main>
    </>
  );
}
