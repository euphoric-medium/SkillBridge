import { ArrowLeft } from "@phosphor-icons/react";
import { Link, useLocation, useParams, useSearchParams } from "react-router";

import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { RunNote, RunResults, RunSkeleton } from "@/features/matches/RunResults";
import { useMatchRun } from "@/features/matches/useMatchHistory";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./HistoryRunPage.module.css";

/**
 * /history/:runId: one past run, read-only (FR-HIS-02, design doc 10.9). It shows the stored ranking,
 * scores and explanations as saved; there is deliberately no way to start a run from here.
 */
export default function HistoryRunPage() {
  const { runId } = useParams();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number.parseInt(params.get("page") ?? "1", 10) || 1);
  const { status, data: run, error, reload } = useMatchRun(runId, page);
  useDocumentTitle(run ? `Past run · ${run.resume_filename}` : status === "notFound" ? "Run not found" : "Past run");

  // Back to the same page of history; only our own "?…" strings are trusted.
  const from = location.state?.fromHistory;
  const back = typeof from === "string" && from.startsWith("?") ? `/history${from}` : "/history";

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <Link to={back} className={styles.back}>
          <ArrowLeft size={16} aria-hidden="true" />
          Back to history
        </Link>

        {status === "loading" && <RunSkeleton label="Loading this past run…" />}

        {status === "notFound" && (
          <>
            <h1 className={styles.title}>Run not found</h1>
            <p className={styles.text}>
              This run may have been deleted with its resume, or the link is wrong.{" "}
              <Link to="/history">See your match history</Link>
            </p>
          </>
        )}

        {status === "error" && (
          <>
            <h1 className={styles.title}>Past run</h1>
            <div className={styles.state}>
              <Banner tone="danger">We couldn&rsquo;t load this run. {error}</Banner>
              <Button variant="secondary" onClick={reload}>
                Try again
              </Button>
            </div>
          </>
        )}

        {status === "ready" && (
          <>
            <header className={styles.head}>
              <h1 className={styles.title}>Matches for {run.resume_filename}</h1>
              <RunNote run={run} />
            </header>

            <Banner tone="info" className={styles.banner}>
              Viewing a past run from <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time>. Its
              results are shown exactly as they were saved.{" "}
              <Link to="/matches">See your latest matches</Link>
            </Banner>
            {!run.profile_confirmed && (
              <Banner tone="warning" className={styles.banner}>
                Provisional: these results come from a profile you hadn&rsquo;t confirmed.{" "}
                <Link to={`/resumes/${run.resume_id}/profile`}>Review and confirm your profile</Link>
              </Banner>
            )}

            <RunResults
              run={run}
              path={`/history/${run.id}`}
              page={page}
              onPage={(next) => {
                setParams(next > 1 ? { page: String(next) } : {}, { state: location.state });
                window.scrollTo?.({ top: 0 });
              }}
            />
          </>
        )}
      </main>
    </>
  );
}
