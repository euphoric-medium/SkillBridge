import { CheckCircle, CircleNotch, WarningCircle } from "@phosphor-icons/react";
import { Link } from "react-router";

import { RUN_STATUS } from "@/api/matches";
import { StatusBadge } from "@/components/StatusBadge/StatusBadge";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { RunNote } from "./RunResults";
import styles from "./RunHistory.module.css";

function outcome(run) {
  if (run.status === RUN_STATUS.COMPLETED) {
    const n = run.result_count;
    return { icon: CheckCircle, tone: "success", label: `${n} ${n === 1 ? "job" : "jobs"} ranked` };
  }
  if (run.status === RUN_STATUS.FAILED) return { icon: WarningCircle, tone: "danger", label: "Failed" };
  return { icon: CircleNotch, tone: "neutral", label: "Still running", spinning: true };
}

function RunRow({ run, from }) {
  return (
    <li className={styles.row}>
      <div className={styles.main}>
        <h3 className={styles.title}>
          <Link to={`/history/${run.id}`} state={{ fromHistory: from }} className={styles.link}>
            <time dateTime={run.created_at}>{formatDateTime(run.created_at)}</time>
            {/* The date alone is ambiguous when read out of context. */}
            <span className="visually-hidden">, {run.resume_filename}</span>
          </Link>
        </h3>
        <p className={styles.meta}>
          <span className={styles.file}>{run.resume_filename}</span> ·{" "}
          {run.profile_confirmed ? "Confirmed profile" : <span className={styles.provisional}>Provisional: profile not confirmed</span>}
        </p>
        {run.status === RUN_STATUS.FAILED && run.failure_message && <p className={styles.failure}>{run.failure_message}</p>}
        <RunNote run={run} withTime={false} />
      </div>
      <StatusBadge {...outcome(run)} className={styles.outcome} />
    </li>
  );
}

/** Past runs as a ruled list (S3), in the backend's order (newest first). `from`: this list's "?page=…". */
export function RunHistory({ runs, from }) {
  return (
    <ul className={styles.list} aria-label="Matching runs">
      {runs.map((run) => (
        <RunRow key={run.id} run={run} from={from} />
      ))}
    </ul>
  );
}
