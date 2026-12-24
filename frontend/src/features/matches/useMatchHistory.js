import { useCallback, useEffect, useState } from "react";

import { getMatchRun, listMatchRuns } from "@/api/matches";
import { useAuth } from "@/auth/AuthProvider";

/**
 * Loads with `fetcher(token, signal)` and reloads on demand. Read-only: nothing here starts a run.
 * status: loading | ready | notFound | error. A 401 is left to the session handler (sign-in page).
 */
function useLoad(fetcher) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setState((s) => ({ ...s, status: "loading" }));
    fetcher(token, signal).then(
      (data) => {
        if (!signal.aborted) setState({ status: "ready", data, error: null });
      },
      (error) => {
        if (error?.name === "AbortError" || signal.aborted || error?.status === 401) return;
        // Another user's run, a deleted one, or a malformed id all read as "not found".
        if (error?.status === 404 || error?.status === 422) setState({ status: "notFound", data: null, error: null });
        else setState({ status: "error", data: null, error: error?.message ?? "Something went wrong." });
      },
    );
    return () => controller.abort();
  }, [fetcher, token, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, reload };
}

/** One page of your matching runs, newest first (FR-HIS-01). */
export function useMatchHistory(page) {
  const fetcher = useCallback((token, signal) => listMatchRuns(token, signal, page), [page]);
  return useLoad(fetcher);
}

/** One past run with a page of its stored results (FR-HIS-02), exactly as saved. */
export function useMatchRun(runId, page) {
  const fetcher = useCallback((token, signal) => getMatchRun(token, runId, page, signal), [runId, page]);
  return useLoad(fetcher);
}
