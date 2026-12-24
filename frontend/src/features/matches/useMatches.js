import { useCallback, useEffect, useState } from "react";

import { RUN_STATUS, getMatchRun, listMatchRuns } from "@/api/matches";
import { getProfile } from "@/api/profiles";
import { listResumes } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";

/**
 * The run to show and what surrounds it.
 * With `runId`: that run. Without: the newest completed run (FR-REC-01), plus the
 * newest run of all when that one is newer and failed or unfinished.
 * status: loading | ready | notFound | error. `run` is null when there is no run yet.
 * `current`: the resume's latest profile revision now, to say when results are out of date.
 */
export function useMatches(runId, page) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", run: null, newer: null, resumes: [], current: null, error: null });
  const [attempt, setAttempt] = useState(0);

  const load = useCallback(
    async (signal) => {
      setState((s) => ({ ...s, status: "loading" }));
      try {
        // Promise.all, so a failure of either request (an abort included) is always handled.
        const [resumes, [run, newer]] = await Promise.all([
          listResumes(token, signal),
          (async () => {
            if (runId) return [await getMatchRun(token, runId, page, signal), null];
            const runs = (await listMatchRuns(token, signal)).items;
            const completed = runs.find((r) => r.status === RUN_STATUS.COMPLETED);
            const newest = runs[0] ?? null;
            const detail = completed ? await getMatchRun(token, completed.id, page, signal) : null;
            return [detail, newest && newest.id !== completed?.id ? newest : null];
          })(),
        ]);
        let current = null;
        if (run) {
          try {
            current = (await getProfile(token, run.resume_id, signal)).revision;
          } catch (error) {
            if (error?.name === "AbortError") throw error; // anything else: just no out-of-date note
          }
        }
        if (signal?.aborted) return;
        setState({ status: "ready", run, newer, resumes, current, error: null });
      } catch (error) {
        if (error?.name === "AbortError" || signal?.aborted || error?.status === 401) return;
        // Another user's run, a deleted one, or a malformed id all read as "not found".
        if (error.status === 404 || error.status === 422) setState((s) => ({ ...s, status: "notFound" }));
        else setState((s) => ({ ...s, status: "error", error: error.message }));
      }
    },
    [token, runId, page],
  );

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, reload };
}
