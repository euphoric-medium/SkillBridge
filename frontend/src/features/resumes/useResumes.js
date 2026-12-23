import { useCallback, useEffect, useState } from "react";

import { isInProgress, listResumes } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import { usePolling } from "@/features/resumes/usePolling";

/**
 * The signed-in user's resumes. status: "loading" | "ready" | "error".
 * While any resume is still being read, the list is fetched again until none is.
 * A failed background check keeps the list on screen and simply tries again later.
 */
export function useResumes() {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", resumes: [], error: null, version: 0 });

  const fetchList = useCallback(
    async (signal, { quiet = false } = {}) => {
      try {
        const resumes = await listResumes(token, signal);
        setState((s) => ({ status: "ready", resumes, error: null, version: s.version + 1 }));
      } catch (error) {
        if (error?.name === "AbortError") return;
        // 401 is handled by the auth provider (the session ends and sign-in opens).
        setState((s) =>
          quiet && s.status === "ready"
            ? { ...s, version: s.version + 1 } // keep what's shown; poll again later
            : { status: "error", resumes: [], error: error.message, version: s.version + 1 },
        );
      }
    },
    [token],
  );

  useEffect(() => {
    const controller = new AbortController();
    fetchList(controller.signal);
    return () => controller.abort();
  }, [fetchList]);

  const poll = useCallback((signal) => fetchList(signal, { quiet: true }), [fetchList]);
  const anyInProgress = state.status === "ready" && state.resumes.some(isInProgress);
  usePolling(anyInProgress, poll, state.version);

  const retry = useCallback(() => {
    setState((s) => ({ ...s, status: "loading", error: null }));
    fetchList();
  }, [fetchList]);

  /** A new upload goes to the top straight away; polling then follows its status. */
  const add = useCallback((resume) => {
    setState((s) => ({ ...s, resumes: [resume, ...s.resumes.filter((r) => r.id !== resume.id)], version: s.version + 1 }));
  }, []);

  return { ...state, retry, add };
}
