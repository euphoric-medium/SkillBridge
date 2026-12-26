import { useState } from "react";
import { useNavigate } from "react-router";

import { deleteAccount } from "@/api/auth";
import { END_REASON, useAuth } from "@/auth/AuthProvider";
import { Button } from "@/components/Button/Button";
import { ConfirmDialog } from "@/components/Dialog/Dialog";
import { PasswordField } from "@/components/FormField/FormField";
import styles from "./DeleteAccount.module.css";

/** "Delete account": a confirmation with the password, then the session ends on the sign-in page. */
export function DeleteAccount() {
  const { token, accountDeleted } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const close = () => {
    setOpen(false);
    setPassword("");
    setError(null);
  };

  const confirm = async () => {
    if (!password) {
      setError("Enter your password to confirm.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await deleteAccount(token, password);
      accountDeleted();
      navigate("/sign-in", { replace: true, state: { reason: END_REASON.DELETED } });
    } catch (failure) {
      setBusy(false);
      if (failure?.status !== 401) setError(failure.message); // 401: the session ends instead
    }
  };

  return (
    <div className={styles.block}>
      <p className={styles.text}>
        Deleting your account removes your resumes, profiles and match history for good. This can&rsquo;t be undone.
      </p>
      <Button variant="danger" onClick={() => setOpen(true)}>
        Delete account
      </Button>
      <ConfirmDialog
        open={open}
        title="Delete your account?"
        confirmLabel="Delete account"
        busyLabel="Deleting…"
        danger
        busy={busy}
        error={error}
        onConfirm={confirm}
        onCancel={close}
      >
        <p>Your resumes, profiles and match history will be deleted with it. Enter your password to confirm.</p>
        <form
          className={styles.form}
          onSubmit={(event) => {
            event.preventDefault();
            confirm();
          }}
        >
          <PasswordField
            id="delete-account-password"
            label="Password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </form>
      </ConfirmDialog>
    </div>
  );
}
