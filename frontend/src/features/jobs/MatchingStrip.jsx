import { CheckCircle, Info } from "@phosphor-icons/react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router";

import { STATUS, isInProgress, listResumes } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import styles from "./MatchingStrip.module.css";

/**
 * Where the candidate stands for matching: matching uses a confirmed profile only.
 * The action itself (POST /matches) arrives with the results page; until then this
 * says which profile it will use, or what to do first.
 */
function readiness(resumes) {
  // The list comes newest first.
  const confirmed = resumes.find((r) => r.status === STATUS.EXTRACTED && r.profile_status === "confirmed");
  if (confirmed) return { kind: "ready", resume: confirmed };
  const toReview = resumes.find((r) => r.status === STATUS.EXTRACTED);
  if (toReview) return { kind: "review", resume: toReview };
  const reading = resumes.find(isInProgress);
  if (reading) return { kind: "reading", resume: reading };
  return { kind: "upload" };
}

/** `onList`: shown above the catalogue (true) or under one job (false); only the wording differs. */
export function MatchingStrip({ onList = false }) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", resumes: [] });

  const load = useCallback(
    async (signal) => {
      try {
        const resumes = await listResumes(token, signal);
        setState({ status: "ready", resumes });
      } catch (error) {
        if (error?.name === "AbortError" || error?.status === 401) return;
        setState({ status: "error", resumes: [] });
      }
    },
    [token],
  );

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  if (state.status === "loading") {
    return (
      <section className={styles.strip} aria-labelledby="matching-heading" aria-busy="true">
        <h2 id="matching-heading" className={styles.title}>
          Matching
        </h2>
        <p className={styles.text}>Checking your profile…</p>
      </section>
    );
  }

  if (state.status === "error") {
    return (
      <section className={styles.strip} aria-labelledby="matching-heading">
        <h2 id="matching-heading" className={styles.title}>
          Matching
        </h2>
        <p className={styles.text}>
          We couldn&rsquo;t check your profile just now. You can still browse every job.{" "}
          <button type="button" className={styles.retry} onClick={() => load()}>
            Try again
          </button>
        </p>
      </section>
    );
  }

  const { kind, resume } = readiness(state.resumes);
  const ready = kind === "ready";
  const Icon = ready ? CheckCircle : Info;
  return (
    <section className={styles.strip} aria-labelledby="matching-heading">
      <h2 id="matching-heading" className={styles.title}>
        <Icon size={16} aria-hidden="true" className={ready ? styles.readyIcon : undefined} />
        {ready ? "Ready for matching" : "Matching needs a confirmed profile"}
      </h2>
      {kind === "ready" && (
        <p className={styles.text}>
          Matching will use your confirmed profile from <span className={styles.file}>{resume.original_filename}</span>.
          Ranked matches with the reasons behind them are coming soon{onList ? "; for now, browse every job below" : ""}.{" "}
          <Link to={`/resumes/${resume.id}/profile`}>Edit profile</Link>
        </p>
      )}
      {kind === "review" && (
        <p className={styles.text}>
          SkillBridge has read <span className={styles.file}>{resume.original_filename}</span>. Check and confirm the
          profile it made, and jobs can then be ranked for you.{" "}
          <Link to={`/resumes/${resume.id}/profile`}>Review profile</Link>
        </p>
      )}
      {kind === "reading" && (
        <p className={styles.text}>
          SkillBridge is still reading <span className={styles.file}>{resume.original_filename}</span>. Once it&rsquo;s
          done, review and confirm the profile it makes. <Link to={`/resumes/${resume.id}`}>See its progress</Link>
        </p>
      )}
      {kind === "upload" && (
        <p className={styles.text}>
          Upload your resume and confirm the profile SkillBridge reads from it, and jobs can then be ranked for you.{" "}
          <Link to="/">Upload a resume</Link>
        </p>
      )}
    </section>
  );
}
