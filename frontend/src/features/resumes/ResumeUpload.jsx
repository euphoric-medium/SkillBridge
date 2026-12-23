import { UploadSimple } from "@phosphor-icons/react";
import { useEffect, useRef, useState } from "react";

import { ACCEPT, RESUME_MAX_SIZE_MB, checkResumeFile, uploadResume } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { cx } from "@/lib/cx";
import styles from "./ResumeUpload.module.css";

/**
 * Pick or drop one PDF/DOCX file; it uploads straight away. Only one upload runs at a
 * time: while it does, the button shows "Uploading…" and further picks and drops are
 * ignored (a ref guards against two drops arriving before React re-renders).
 */
export function ResumeUpload({ onUploaded }) {
  const { token } = useAuth();
  const inputRef = useRef(null);
  const busyRef = useRef(false);
  const controllerRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  async function upload(file) {
    if (!file || busyRef.current) return;
    setNotice(null);
    const problem = checkResumeFile(file);
    if (problem) {
      setError(problem);
      return;
    }
    busyRef.current = true;
    setUploading(true);
    setError(null);
    controllerRef.current = new AbortController();
    try {
      const resume = await uploadResume(token, file, controllerRef.current.signal);
      setNotice(`${resume.original_filename} is uploaded. Its progress is shown in the list below.`);
      onUploaded(resume);
    } catch (failure) {
      if (failure?.name === "AbortError") return;
      if (failure?.status !== 401) setError(failure.message); // 401: the session ends instead
    } finally {
      busyRef.current = false;
      setUploading(false);
      if (inputRef.current) inputRef.current.value = ""; // the same file can be picked again
    }
  }

  const onDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    if (event.dataTransfer.files.length > 1) {
      setError("Upload one resume at a time.");
      return;
    }
    upload(event.dataTransfer.files[0]);
  };

  const onDragOver = (event) => {
    event.preventDefault(); // allows the drop
    if (!busyRef.current) setDragging(true);
  };

  return (
    <div>
      <div
        className={cx(styles.zone, dragging && styles.dragging, uploading && styles.busy)}
        onDragOver={onDragOver}
        onDragLeave={(event) => {
          // Moving onto the text or button inside fires dragleave too; only a real exit counts.
          if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false);
        }}
        onDrop={onDrop}
      >
        <p className={styles.prompt}>
          <span className={styles.lead}>Drop your resume here, or choose a file.</span>
          <span className={styles.hint}>PDF or DOCX, up to {RESUME_MAX_SIZE_MB} MB.</span>
        </p>
        <Button
          variant="primary"
          icon={UploadSimple}
          loading={uploading}
          loadingLabel="Uploading…"
          onClick={() => inputRef.current?.click()}
        >
          Choose file
        </Button>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          className="visually-hidden"
          tabIndex={-1}
          aria-label="Resume file"
          disabled={uploading}
          onChange={(event) => upload(event.target.files?.[0])}
        />
      </div>
      <div className={styles.messages} aria-live="polite">
        {error && <Banner tone="danger">{error}</Banner>}
        {notice && !error && <Banner tone="success">{notice}</Banner>}
      </div>
    </div>
  );
}
