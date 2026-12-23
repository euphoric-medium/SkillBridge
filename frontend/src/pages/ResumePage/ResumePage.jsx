import { ArrowLeft, ArrowRight, CircleNotch, Trash } from "@phosphor-icons/react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { STATUS, deleteResume, getResume, isInProgress } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { ConfirmDialog } from "@/components/Dialog/Dialog";
import { StatusBadge } from "@/components/StatusBadge/StatusBadge";
import {
  fileTypeLabel,
  formatDateTime,
  formatSize,
  profileLabel,
  statusDisplay,
} from "@/features/resumes/resumeDisplay";
import { usePolling } from "@/features/resumes/usePolling";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./ResumePage.module.css";

/** One resume, re-checked while it is being read. status: loading | ready | notFound | error. */
function useResume(id) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", resume: null, error: null, version: 0 });

  const fetchOne = useCallback(
    async (signal, { quiet = false } = {}) => {
      try {
        const resume = await getResume(token, id, signal);
        setState((s) => ({ status: "ready", resume, error: null, version: s.version + 1 }));
      } catch (error) {
        if (error?.name === "AbortError") return;
        setState((s) => {
          // A malformed id is a 422; to the candidate it's the same as a missing resume.
          if (error.status === 404 || error.status === 422) return { status: "notFound", resume: null, error: null, version: s.version + 1 };
          if (quiet && s.status === "ready") return { ...s, version: s.version + 1 };
          return { status: "error", resume: null, error: error.message, version: s.version + 1 };
        });
      }
    },
    [token, id],
  );

  useEffect(() => {
    const controller = new AbortController();
    setState((s) => ({ ...s, status: "loading" }));
    fetchOne(controller.signal);
    return () => controller.abort();
  }, [fetchOne]);

  const poll = useCallback((signal) => fetchOne(signal, { quiet: true }), [fetchOne]);
  usePolling(state.status === "ready" && isInProgress(state.resume), poll, state.version);

  const retry = useCallback(() => {
    setState((s) => ({ ...s, status: "loading" }));
    fetchOne();
  }, [fetchOne]);

  return { ...state, retry };
}

function BackLink() {
  return (
    <Link to="/" className={styles.back}>
      <ArrowLeft size={16} aria-hidden="true" />
      Back to your dashboard
    </Link>
  );
}

function DeleteSection({ resume }) {
  const { token } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function confirm() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await deleteResume(token, resume.id);
    } catch (failure) {
      if (failure?.status === 401) return; // the session ends; sign-in opens
      if (failure?.status !== 404) {
        // 404: already gone (deleted in another tab), which is what was asked for.
        setError(failure.message);
        setBusy(false);
        return;
      }
    }
    navigate("/", { replace: true, state: { notice: `${resume.original_filename} was deleted.` } });
  }

  return (
    <section className={styles.danger} aria-labelledby="delete-heading">
      <h2 id="delete-heading" className={styles.sectionTitle}>
        Delete this resume
      </h2>
      <p className={styles.text}>
        This removes the file, the profile SkillBridge extracted from it, and any job matches made from it. It
        can&rsquo;t be undone.
      </p>
      <Button variant="danger" icon={Trash} onClick={() => setOpen(true)}>
        Delete resume
      </Button>
      <ConfirmDialog
        open={open}
        danger
        title={`Delete “${resume.original_filename}”?`}
        confirmLabel="Delete resume"
        busyLabel="Deleting…"
        busy={busy}
        error={error}
        onConfirm={confirm}
        onCancel={() => {
          setOpen(false);
          setError(null);
        }}
      >
        The file, its extracted profile and any job matches made from it will be removed for good.
      </ConfirmDialog>
    </section>
  );
}

function ResumeDetails({ resume }) {
  const profile = profileLabel(resume);
  return (
    <>
      <h1 className={styles.title}>{resume.original_filename}</h1>

      {resume.status === STATUS.FAILED && (
        <Banner tone="danger" className={styles.banner}>
          {resume.failure_message ?? "This file couldn't be read. Delete it and upload another file."}
        </Banner>
      )}
      {isInProgress(resume) && (
        <p className={styles.progress} role="status">
          SkillBridge is reading this resume. This page updates by itself, and you can leave it meanwhile.
        </p>
      )}
      {resume.status === STATUS.EXTRACTED && (
        <div className={styles.next}>
          <p className={styles.text}>
            {resume.profile_status === "confirmed"
              ? "Your profile from this resume is confirmed. You can still correct it; changes need confirming again."
              : "SkillBridge has read this resume. Check the profile it made, correct anything wrong, then confirm it."}
          </p>
          <Link to={`/resumes/${resume.id}/profile`} className={styles.primaryLink}>
            {resume.profile_status === "confirmed" ? "Edit profile" : "Review profile"}
            <ArrowRight size={20} aria-hidden="true" />
          </Link>
        </div>
      )}

      <section className={styles.section} aria-labelledby="details-heading">
        <h2 id="details-heading" className={styles.sectionTitle}>
          Details
        </h2>
        <dl>
          <div className={styles.row}>
            <dt>Status</dt>
            <dd>
              <StatusBadge {...statusDisplay(resume.status)} />
            </dd>
          </div>
          <div className={styles.row}>
            <dt>File</dt>
            <dd className={styles.figure}>
              {fileTypeLabel(resume.file_type)} · {formatSize(resume.file_size)}
            </dd>
          </div>
          <div className={styles.row}>
            <dt>Uploaded</dt>
            <dd className={styles.mono}>
              <time dateTime={resume.created_at}>{formatDateTime(resume.created_at)}</time>
            </dd>
          </div>
          <div className={styles.row}>
            <dt>Profile</dt>
            <dd>{profile ?? "Available once the resume has been read"}</dd>
          </div>
        </dl>
      </section>

      <DeleteSection resume={resume} />
    </>
  );
}

/** /resumes/:resumeId: one resume's details, its processing state, and deletion. */
export default function ResumePage() {
  const { resumeId } = useParams();
  const { status, resume, error, retry } = useResume(resumeId);
  useDocumentTitle(status === "ready" ? resume.original_filename : status === "notFound" ? "Resume not found" : "Resume");

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <BackLink />
        {status === "loading" && (
          <p className={styles.loading} role="status">
            <CircleNotch size={20} aria-hidden="true" className={styles.spinner} />
            Loading this resume…
          </p>
        )}
        {status === "notFound" && (
          <>
            <h1 className={styles.title}>Resume not found</h1>
            <p className={styles.text}>
              It may have been deleted, or the link is wrong. Your resumes are listed on your dashboard.
            </p>
          </>
        )}
        {status === "error" && (
          <div className={styles.state}>
            <Banner tone="danger">We couldn&rsquo;t load this resume. {error}</Banner>
            <Button variant="secondary" onClick={retry}>
              Try again
            </Button>
          </div>
        )}
        {status === "ready" && <ResumeDetails resume={resume} />}
      </main>
    </>
  );
}
