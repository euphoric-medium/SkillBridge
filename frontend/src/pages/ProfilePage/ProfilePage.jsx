import { ArrowCounterClockwise, ArrowLeft, CheckCircle, FloppyDisk } from "@phosphor-icons/react";
import { useEffect, useRef } from "react";
import { Link, useParams } from "react-router";

import { STATUS } from "@/api/resumes";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { StatusBadge } from "@/components/StatusBadge/StatusBadge";
import { ContactSection } from "@/features/profile/ContactSection";
import { EntrySection } from "@/features/profile/EntrySection";
import { SECTION_ORDER } from "@/features/profile/sections";
import { SkillsEditor } from "@/features/profile/SkillsEditor";
import { useProfileReview } from "@/features/profile/useProfileReview";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./ProfilePage.module.css";

/** Ask before leaving the site (closing the tab, reloading) with unsaved edits. */
function useLeaveWarning(active) {
  useEffect(() => {
    if (!active) return undefined;
    const warn = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [active]);
}

function Skeleton() {
  return (
    <div aria-busy="true">
      <span className="visually-hidden" role="status">
        Loading your profile…
      </span>
      <div className={styles.skeleton} aria-hidden="true">
        <span className={styles.barTitle} />
        <span className={styles.barMeta} />
        {[0, 1, 2].map((key) => (
          <span key={key} className={styles.barRow} />
        ))}
      </div>
    </div>
  );
}

function RevisionNote({ profile }) {
  const { revision } = profile;
  const confirmed = revision.status === "confirmed";
  return (
    <p className={styles.note}>
      revision {revision.revision_number} · {confirmed ? "confirmed" : "not confirmed"} ·{" "}
      {confirmed ? (
        <time dateTime={revision.confirmed_at}>{formatDateTime(revision.confirmed_at)}</time>
      ) : (
        <>
          saved <time dateTime={revision.created_at}>{formatDateTime(revision.created_at)}</time>
        </>
      )}
    </p>
  );
}

/** The top-of-page state: what confirming means, and whether this version is confirmed. */
function StateBanner({ confirmed, dirty }) {
  if (confirmed && dirty) {
    return (
      <Banner tone="info" className={styles.banner}>
        You&rsquo;re changing a confirmed profile. Saving creates a new version, and matching uses it only after you
        confirm it again.
      </Banner>
    );
  }
  if (confirmed) {
    return (
      <Banner tone="success" className={styles.banner}>
        Profile confirmed. Matching will use this version. You can still edit it; any change you save will need
        confirming again. <Link to="/matches">Find my matches</Link>
      </Banner>
    );
  }
  return (
    <Banner tone="info" className={styles.banner}>
      Check what SkillBridge read from your resume, fix anything that&rsquo;s wrong, then confirm it. Job matching uses
      only a confirmed profile.
    </Banner>
  );
}

function Review({ review, resumeId }) {
  const { resume, profile, draft, setDraft, rejected, setRejected, errors, dirty, busy, message, submit, discard, reload } =
    review;
  const confirmed = profile.revision.status === "confirmed";
  const alertRef = useRef(null);
  const disabled = Boolean(busy);
  useLeaveWarning(dirty);

  // Problems are announced and get focus, so keyboard users land on the explanation.
  useEffect(() => {
    if (message && (message.tone === "danger" || message.tone === "warning")) alertRef.current?.focus();
  }, [message]);

  const update = (key) => (value) => setDraft((d) => ({ ...d, [key]: value }));
  const problem = message && (message.tone === "danger" || message.tone === "warning");

  let footerNote;
  if (busy === "saving") footerNote = "Saving…";
  else if (busy === "confirming") footerNote = dirty ? "Saving and confirming…" : "Confirming…";
  else if (dirty) footerNote = confirmed ? "Unsaved changes · will need confirming again" : "Unsaved changes";
  else if (message && !problem) footerNote = message.text;
  else footerNote = confirmed ? "Confirmed · no unsaved changes" : "No unsaved changes";

  return (
    <>
      <header className={styles.head}>
        <h1 className={styles.title}>Review your profile</h1>
        <p className={styles.file}>From {resume.original_filename}</p>
        <RevisionNote profile={profile} />
      </header>

      {problem ? (
        <div ref={alertRef} tabIndex={-1} className={styles.alert}>
          <Banner tone={message.tone} className={styles.banner}>
            <p>{message.text}</p>
            {message.form && <p className={styles.alertDetail}>{message.form}</p>}
            {message.kind === "conflict" && (
              <Button variant="secondary" icon={ArrowCounterClockwise} className={styles.alertAction} onClick={reload}>
                Reload the latest version
              </Button>
            )}
          </Banner>
        </div>
      ) : (
        <StateBanner confirmed={confirmed} dirty={dirty} />
      )}

      <SkillsEditor
        skills={draft.skills}
        rejected={rejected}
        errors={errors}
        disabled={disabled}
        onChange={update("skills")}
        onRejectedChange={setRejected}
      />

      {SECTION_ORDER.map((section) => (
        <EntrySection
          key={section}
          section={section}
          entries={draft[section]}
          errors={errors}
          disabled={disabled}
          onChange={update(section)}
        />
      ))}

      <ContactSection
        summary={draft.summary}
        personal={draft.personal}
        errors={errors}
        disabled={disabled}
        onSummaryChange={update("summary")}
        onPersonalChange={update("personal")}
      />

      <div className={styles.footer}>
        <div className={styles.footerInner}>
          <p className={styles.footerNote} role="status">
            {footerNote}
          </p>
          <div className={styles.actions}>
            {dirty && (
              <Button variant="quiet" disabled={disabled} onClick={discard} className={styles.discard}>
                Discard changes
              </Button>
            )}
            <Button
              variant="secondary"
              icon={FloppyDisk}
              loading={busy === "saving"}
              loadingLabel="Saving…"
              aria-disabled={busy ? true : undefined}
              onClick={() => busy || submit()}
            >
              Save changes
            </Button>
            {confirmed && !dirty ? (
              <StatusBadge icon={CheckCircle} label="Confirmed" tone="success" className={styles.confirmedBadge} />
            ) : (
              <Button
                variant="primary"
                icon={CheckCircle}
                loading={busy === "confirming"}
                loadingLabel={dirty ? "Saving and confirming…" : "Confirming…"}
                aria-disabled={busy ? true : undefined}
                onClick={() => busy || submit({ confirm: true })}
              >
                {dirty ? "Save and confirm" : "Confirm profile"}
              </Button>
            )}
          </div>
        </div>
      </div>
      <p className={styles.after}>
        <Link to={`/resumes/${resumeId}`}>Back to the resume details</Link>
      </p>
    </>
  );
}

/** /resumes/:resumeId/profile: check, correct and confirm the profile read from a resume. */
export default function ProfilePage() {
  const { resumeId } = useParams();
  const review = useProfileReview(resumeId);
  const { status, resume, error, reload } = review;
  useDocumentTitle(status === "notFound" ? "Resume not found" : "Review your profile");

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <Link to={status === "notFound" ? "/" : `/resumes/${resumeId}`} className={styles.back}>
          <ArrowLeft size={16} aria-hidden="true" />
          {status === "notFound" ? "Back to your dashboard" : "Back to the resume"}
        </Link>

        {status === "loading" && <Skeleton />}

        {status === "notFound" && (
          <>
            <h1 className={styles.title}>Resume not found</h1>
            <p className={styles.text}>
              It may have been deleted, or the link is wrong. Your resumes are listed on your dashboard.
            </p>
          </>
        )}

        {status === "notReady" && (
          <>
            <h1 className={styles.title}>There&rsquo;s no profile to review yet</h1>
            <p className={styles.text}>
              {resume?.status === STATUS.FAILED
                ? "SkillBridge couldn't read this resume, so no profile was made from it. Upload another file from your dashboard."
                : "SkillBridge is still reading this resume. The profile appears here once it's done, usually within a minute."}
            </p>
            {resume?.status !== STATUS.FAILED && (
              <Button variant="secondary" icon={ArrowCounterClockwise} className={styles.stateAction} onClick={reload}>
                Check again
              </Button>
            )}
          </>
        )}

        {status === "error" && (
          <div className={styles.state}>
            <Banner tone="danger">We couldn&rsquo;t load your profile. {error}</Banner>
            <Button variant="secondary" onClick={reload}>
              Try again
            </Button>
          </div>
        )}

        {status === "ready" && review.draft && <Review review={review} resumeId={resumeId} />}
      </main>
    </>
  );
}
