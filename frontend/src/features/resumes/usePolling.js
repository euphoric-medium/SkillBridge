import { useEffect, useRef } from "react";

// Reading a resume usually takes seconds, so check often at first and then back off.
export const POLL_FAST_MS = 2000;
export const POLL_SLOW_MS = 5000;
const FAST_FOR_MS = 30_000;

/**
 * While `active`, calls `check(signal)` repeatedly: every 2 s for the first 30 s, then
 * every 5 s. Each check starts only after the previous one finished, so slow responses
 * never pile up. `version` should change whenever new data arrives (it restarts the wait).
 */
export function usePolling(active, check, version) {
  const startedAt = useRef(null);

  useEffect(() => {
    if (!active) {
      startedAt.current = null;
      return undefined;
    }
    startedAt.current ??= Date.now();
    const delay = Date.now() - startedAt.current < FAST_FOR_MS ? POLL_FAST_MS : POLL_SLOW_MS;
    const controller = new AbortController();
    const timer = setTimeout(() => check(controller.signal), delay);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [active, check, version]);
}
