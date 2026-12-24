import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router";

import { listJobs } from "@/api/jobs";
import { useAuth } from "@/auth/AuthProvider";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { JobFilters } from "@/features/jobs/JobFilters";
import { JobList } from "@/features/jobs/JobList";
import { MatchingStrip } from "@/features/jobs/MatchingStrip";
import { paramsFromQuery, queryFromParams } from "@/features/jobs/jobDisplay";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./JobsPage.module.css";

/** Loads the page of jobs the URL describes. status: loading | ready | error. */
function useJobs(query, key) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState((s) => ({ ...s, status: "loading" }));
    listJobs(token, query, controller.signal)
      .then((data) => {
        // A newer query replaced this one: its answer must not overwrite the newer one.
        if (!controller.signal.aborted) setState({ status: "ready", data, error: null });
      })
      .catch((error) => {
        if (controller.signal.aborted || error?.name === "AbortError" || error?.status === 401) return;
        // A 422 here means the URL held a value the API refuses (e.g. a one-letter search).
        const message = error.status === 422 ? "Some of the search or filter values aren't valid. Clear them and try again." : error.message;
        setState({ status: "error", data: null, error: message });
      });
    return () => controller.abort();
    // `key` is the query in URL form: refetch only when it really changes (query is derived from it).
  }, [token, key, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}

function resultsLine(data, query) {
  const count = `${data.total} ${data.total === 1 ? "job" : "jobs"}`;
  return query.q ? `${count} for “${query.q}”` : count;
}

/** /jobs: every active listing, with keyword search, filters and pages (design doc 10.7). */
export default function JobsPage() {
  useDocumentTitle("Jobs");
  const [params, setParams] = useSearchParams();
  const query = useMemo(() => queryFromParams(params), [params]);
  const key = paramsFromQuery(query).toString();
  const { status, data, error, retry } = useJobs(query, key);
  const resultsRef = useRef(null);
  const focusResults = useRef(false);

  // The router applies URL changes a moment later, so two quick changes (a menu, then
  // another) must build on the latest intended query, not on the last rendered one.
  const latest = useRef(query);
  useEffect(() => {
    latest.current = query; // also follows Back/Forward and edited URLs
  }, [query]);

  const go = useCallback(
    (next, { focus = false } = {}) => {
      latest.current = next;
      focusResults.current = focus;
      setParams(paramsFromQuery(next));
    },
    [setParams],
  );

  const apply = (changes) => go({ ...latest.current, ...changes, page: 1 });
  const clear = () => go({ page: 1 }, { focus: true });
  const toPage = (page) => go({ ...latest.current, page }, { focus: true });

  // After paging or clearing, move to the results so keyboard and screen-reader users follow.
  useEffect(() => {
    if (status === "ready" && focusResults.current) {
      focusResults.current = false;
      resultsRef.current?.focus();
      resultsRef.current?.scrollIntoView?.({ block: "start" });
    }
  }, [status, key]);

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <h1 className={styles.title}>Jobs</h1>
        <p className={styles.lead}>
          Every open listing for students and new graduates. Search and filter them, then open one for the full
          description and skills.
        </p>

        <div className={styles.strip}>
          <MatchingStrip onList />
        </div>

        <div className={styles.filters}>
          <JobFilters key={`${query.q}|${query.location}|${query.company}`} query={query} onApply={apply} onClear={clear} />
        </div>

        <section className={styles.results} aria-labelledby="results-heading">
          <h2 id="results-heading" ref={resultsRef} tabIndex={-1} className={styles.resultsTitle}>
            <span className="visually-hidden">Results: </span>
            <span role="status">
              {status === "ready" ? resultsLine(data, query) : status === "loading" ? "Loading jobs…" : "Results"}
            </span>
          </h2>
          <JobList
            status={status}
            data={data}
            error={error}
            query={query}
            from={params.toString() ? `?${params}` : ""}
            onRetry={retry}
            onClear={clear}
            onPage={toPage}
          />
        </section>
      </main>
    </>
  );
}
