import { MagnifyingGlass } from "@phosphor-icons/react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { startMatch } from "@/api/matches";
import { STATUS } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { matchableResumes } from "./matchDisplay";
import styles from "./MatchAction.module.css";

/**
 * "Find my matches": starts one run for a resume with a confirmed profile. The request
 * stays open until the run has finished, so a second click is ignored meanwhile.
 * `onBusy(bool)` lets the page dim older results; `onDone(run)` receives the finished run.
 */
export function MatchAction({ resumes, preferredResumeId, label = "Find my matches", onBusy, onDone }) {
  const { token } = useAuth();
  const ready = matchableResumes(resumes);
  const [chosen, setChosen] = useState(() =>
    ready.some((r) => r.id === preferredResumeId) ? preferredResumeId : ready[0]?.id,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const busyRef = useRef(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true; // set again after StrictMode's test unmount
    return () => {
      mounted.current = false;
    };
  }, []);

  if (ready.length === 0) {
    const toReview = resumes.find((r) => r.status === STATUS.EXTRACTED);
    return (
      <div className={styles.action}>
        <p className={styles.text}>
          Matching uses a confirmed profile only, so jobs are ranked on details you have checked.{" "}
          {toReview ? (
            <Link to={`/resumes/${toReview.id}/profile`}>Review and confirm your profile</Link>
          ) : (
            <Link to="/">Upload a resume</Link>
          )}
        </p>
      </div>
    );
  }

  async function run() {
    if (busyRef.current || !chosen) return;
    busyRef.current = true;
    setBusy(true);
    setError(null);
    onBusy?.(true);
    try {
      const result = await startMatch(token, chosen);
      if (mounted.current) onDone(result);
    } catch (failure) {
      if (failure?.status === 401 || !mounted.current) return; // the session ends; sign-in opens
      setError(failure.message);
    } finally {
      busyRef.current = false;
      if (mounted.current) {
        setBusy(false);
        onBusy?.(false);
      }
    }
  }

  return (
    <div className={styles.action}>
      <div className={styles.row}>
        {ready.length > 1 && (
          <div className={styles.select}>
            <label htmlFor="match-resume" className={styles.label}>
              Resume to match
            </label>
            <select
              id="match-resume"
              className={styles.control}
              value={chosen}
              disabled={busy}
              onChange={(event) => setChosen(event.target.value)}
            >
              {ready.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          </div>
        )}
        <Button variant="primary" icon={MagnifyingGlass} loading={busy} loadingLabel="Finding matches…" onClick={run} className={styles.button}>
          {label}
        </Button>
      </div>
      {busy && (
        <p className={styles.progress} role="status">
          Ranking every open job against your confirmed profile. The first run after SkillBridge starts can take a
          minute or two; later runs take a few seconds.
        </p>
      )}
      {error && (
        <Banner tone="danger" className={styles.error}>
          {error}
        </Banner>
      )}
    </div>
  );
}
