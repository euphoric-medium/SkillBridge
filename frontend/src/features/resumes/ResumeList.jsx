import { Link } from "react-router";

import { STATUS } from "@/api/resumes";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { StatusBadge } from "@/components/StatusBadge/StatusBadge";
import {
  fileTypeLabel,
  formatDate,
  formatSize,
  profileLabel,
  statusDisplay,
} from "@/features/resumes/resumeDisplay";
import styles from "./ResumeList.module.css";

function ResumeRow({ resume }) {
  const profile = profileLabel(resume);
  return (
    <li className={styles.row}>
      <div className={styles.main}>
        <Link to={`/resumes/${resume.id}`} className={styles.name}>
          {resume.original_filename}
        </Link>
        <p className={styles.meta}>
          {fileTypeLabel(resume.file_type)} · {formatSize(resume.file_size)}
          {profile && <> · {profile}</>}
        </p>
        {resume.status === STATUS.FAILED && resume.failure_message && (
          <p className={styles.failure}>{resume.failure_message}</p>
        )}
        {resume.status === STATUS.EXTRACTED && (
          <Link to={`/resumes/${resume.id}/profile`} className={styles.review}>
            {resume.profile_status === "confirmed" ? "Edit profile" : "Review profile"}{" "}
            <span className="visually-hidden">for {resume.original_filename}</span>
          </Link>
        )}
      </div>
      <div className={styles.side}>
        <StatusBadge {...statusDisplay(resume.status)} />
        <time className={styles.date} dateTime={resume.created_at}>
          {formatDate(resume.created_at)}
        </time>
      </div>
    </li>
  );
}

/** The dashboard's resume list: loading, error, empty and the ruled rows (design doc S3). */
export function ResumeList({ status, resumes, error, onRetry }) {
  if (status === "loading") {
    return (
      <div className={styles.skeleton} aria-busy="true">
        <span className="visually-hidden" role="status">
          Loading your resumes…
        </span>
        {[0, 1].map((key) => (
          <div key={key} className={styles.skeletonRow} aria-hidden="true">
            <span className={styles.barTitle} />
            <span className={styles.barMeta} />
          </div>
        ))}
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className={styles.state}>
        <Banner tone="danger">We couldn&rsquo;t load your resumes. {error}</Banner>
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }

  if (resumes.length === 0) {
    return (
      <div className={styles.empty}>
        <h3 className={styles.emptyTitle}>No resumes yet</h3>
        <p className={styles.emptyText}>
          Upload your resume above. SkillBridge reads it and builds a profile from your skills, experience,
          projects and education.
        </p>
      </div>
    );
  }

  return (
    <ul className={styles.list} aria-label="Your resumes">
      {resumes.map((resume) => (
        <ResumeRow key={resume.id} resume={resume} />
      ))}
    </ul>
  );
}
