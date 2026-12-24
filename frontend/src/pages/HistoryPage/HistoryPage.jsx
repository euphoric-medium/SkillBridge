import { useEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router";

import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { Pagination } from "@/components/Pagination/Pagination";
import { RunHistory } from "@/features/matches/RunHistory";
import { useMatchHistory } from "@/features/matches/useMatchHistory";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./HistoryPage.module.css";

function Skeleton() {
  return (
    <div className={styles.skeleton} aria-busy="true">
      <span className="visually-hidden" role="status">
        Loading your match history…
      </span>
      {[0, 1, 2].map((key) => (
        <span key={key} className={styles.barRow} aria-hidden="true" />
      ))}
    </div>
  );
}

/** /history: every matching run you've made, newest first (FR-HIS-01). Viewing never starts a run. */
export default function HistoryPage() {
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number.parseInt(params.get("page") ?? "1", 10) || 1);
  const { status, data, error, reload } = useMatchHistory(page);
  const heading = useRef(null);
  const paged = useRef(false);
  useDocumentTitle("Match history");

  // After moving to another page, put focus on the list's heading so reading starts there.
  useEffect(() => {
    if (status === "ready" && paged.current) {
      paged.current = false;
      heading.current?.focus();
    }
  }, [status]);

  const goTo = (next) => {
    paged.current = true;
    setParams(next > 1 ? { page: String(next) } : {});
    window.scrollTo?.({ top: 0 });
  };

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <header className={styles.head}>
          <h1 className={styles.title}>Match history</h1>
          <p className={styles.intro}>
            Every matching run you&rsquo;ve made, newest first. Opening one shows its results exactly as they were
            saved, even after your profile or the jobs have changed.
          </p>
        </header>

        {status === "loading" && <Skeleton />}

        {status === "error" && (
          <div className={styles.state}>
            <Banner tone="danger">We couldn&rsquo;t load your match history. {error}</Banner>
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          </div>
        )}

        {status === "ready" && data.total === 0 && (
          <div className={styles.empty}>
            <h2 className={styles.subTitle}>No matching runs yet</h2>
            <p className={styles.text}>
              Each time you find your matches, the run is saved here with its results, so you can come back to it.{" "}
              <Link to="/matches">Find your matches</Link>
            </p>
          </div>
        )}

        {status === "ready" && data.total > 0 && data.items.length === 0 && (
          <div className={styles.empty}>
            <h2 className={styles.subTitle}>This page is empty</h2>
            <p className={styles.text}>
              You have {data.total} {data.total === 1 ? "run" : "runs"}, but not this many pages.{" "}
              <Link to="/history">Go to the first page</Link>
            </p>
          </div>
        )}

        {status === "ready" && data.items.length > 0 && (
          <section className={styles.runs} aria-labelledby="runs-heading">
            <h2 id="runs-heading" ref={heading} tabIndex={-1} className={styles.runsTitle}>
              {data.total} {data.total === 1 ? "matching run" : "matching runs"}
              {data.pages > 1 && (
                <>
                  {" "}
                  <span className={styles.range}>· page {data.page} of {data.pages}</span>
                </>
              )}
            </h2>
            <RunHistory runs={data.items} from={page > 1 ? `?page=${page}` : ""} />
            <Pagination page={data.page} pages={data.pages} onPage={goTo} label="Pages of matching runs" />
          </section>
        )}
      </main>
    </>
  );
}
