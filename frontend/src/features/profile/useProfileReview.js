import { useCallback, useEffect, useRef, useState } from "react";

import { confirmProfile, getProfile, saveProfile } from "@/api/profiles";
import { STATUS, getResume } from "@/api/resumes";
import { useAuth } from "@/auth/AuthProvider";
import { isDirty, toDraft, toUpdate } from "./draft";
import { profileErrors } from "./errors";

const CONFLICT = /changed since you opened it/i;

/**
 * Loads a resume and its latest profile, and saves and confirms edits.
 * status: loading | ready | notReady | notFound | error.
 * busy: null | "saving" | "confirming". message: {tone, text, kind?} for the page.
 */
export function useProfileReview(resumeId) {
  const { token } = useAuth();
  const [load, setLoad] = useState({ status: "loading", resume: null, error: null });
  const [profile, setProfile] = useState(null); // the saved ProfileOut
  const [saved, setSaved] = useState(null); // its draft, to compare against
  const [draft, setDraft] = useState(null);
  const [rejected, setRejected] = useState([]);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(null);
  const [message, setMessage] = useState(null);
  const busyRef = useRef(false);

  const apply = useCallback((profileOut) => {
    const fresh = toDraft(profileOut);
    setProfile(profileOut);
    setSaved(fresh);
    setDraft(fresh);
    setRejected([]);
    setErrors({});
  }, []);

  const fetchAll = useCallback(
    async (signal) => {
      setLoad((s) => ({ ...s, status: "loading" }));
      try {
        const resume = await getResume(token, resumeId, signal);
        if (resume.status !== STATUS.EXTRACTED) {
          setLoad({ status: "notReady", resume, error: null });
          return;
        }
        const profileOut = await getProfile(token, resumeId, signal);
        apply(profileOut);
        setMessage(null);
        setLoad({ status: "ready", resume, error: null });
      } catch (error) {
        if (error?.name === "AbortError" || error?.status === 401) return;
        if (error.status === 404 || error.status === 422) setLoad({ status: "notFound", resume: null, error: null });
        else if (error.status === 409) setLoad((s) => ({ status: "notReady", resume: s.resume, error: null }));
        else setLoad({ status: "error", resume: null, error: error.message });
      }
    },
    [token, resumeId, apply],
  );

  useEffect(() => {
    const controller = new AbortController();
    fetchAll(controller.signal);
    return () => controller.abort();
  }, [fetchAll]);

  const reload = useCallback(() => fetchAll(), [fetchAll]);
  const dirty = Boolean(draft && saved && isDirty(draft, saved));

  /** Save the draft (when changed), then confirm the latest revision when asked. */
  const submit = useCallback(
    async ({ confirm = false } = {}) => {
      if (busyRef.current || !draft) return;
      busyRef.current = true;
      setBusy(confirm ? "confirming" : "saving");
      setMessage(null);
      let current = profile;
      try {
        if (isDirty(draft, saved)) {
          const result = await saveProfile(token, resumeId, toUpdate(draft));
          const created = result.revision.revision_number !== draft.baseRevision;
          current = result;
          apply(result);
          setMessage(
            created
              ? { tone: "success", text: `Changes saved as revision ${result.revision.revision_number}.` }
              : { tone: "info", text: "No changes to save." },
          );
        } else if (!confirm) {
          setMessage({ tone: "info", text: "No changes to save." });
        }
        if (confirm) {
          const result = await confirmProfile(token, resumeId, current.revision.revision_number);
          apply(result);
          setMessage({ tone: "success", text: "Profile confirmed. Matching will use this version.", kind: "confirmed" });
        }
      } catch (error) {
        if (error?.status === 401) return; // the session ends; sign-in opens
        if (error.status === 422) {
          const mapped = profileErrors(error.issues, draft);
          const count = Object.keys(mapped).length;
          setErrors(mapped);
          setMessage({
            tone: "danger",
            kind: "invalid",
            text:
              count === 1
                ? "Nothing was saved. One detail needs fixing; it's marked below."
                : `Nothing was saved. ${count || "Some"} details need fixing; they're marked below.`,
            form: mapped.form,
          });
        } else if (error.status === 409 && CONFLICT.test(error.message)) {
          setMessage({
            tone: "warning",
            kind: "conflict",
            text: "This profile was changed somewhere else (perhaps in another tab) since you opened it. Reload it to see the latest version, then make your changes again.",
          });
        } else if (error.status === 409) {
          setMessage({ tone: "danger", text: "This resume's profile isn't available any more. Go back to the resume to check its status." });
        } else if (error.status === 404) {
          setMessage({ tone: "danger", text: "This resume no longer exists. It may have been deleted in another tab." });
        } else {
          setMessage({ tone: "danger", text: `Nothing was saved. ${error.message}` });
        }
      } finally {
        busyRef.current = false;
        setBusy(null);
      }
    },
    [draft, saved, profile, token, resumeId, apply],
  );

  const discard = useCallback(() => {
    setDraft(saved);
    setRejected([]);
    setErrors({});
    setMessage({ tone: "info", text: "Your changes were discarded." });
  }, [saved]);

  return {
    ...load,
    profile,
    draft,
    setDraft,
    rejected,
    setRejected,
    errors,
    dirty,
    busy,
    message,
    submit,
    discard,
    reload,
  };
}
