import { useEffect, useId, useRef } from "react";

import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import styles from "./Dialog.module.css";

/**
 * A confirmation dialog (design doc 9.11) on the browser's own modal <dialog>: it keeps
 * focus inside, closes on Escape, and the page behind can't be used meanwhile.
 * Focus starts on Cancel, the safe choice, and goes back to the opener on close.
 * While `busy` the dialog can't be dismissed, so a request in flight isn't abandoned.
 */
export function ConfirmDialog({
  open,
  title,
  children,
  confirmLabel,
  busyLabel,
  danger = false,
  busy = false,
  error,
  onConfirm,
  onCancel,
}) {
  const ref = useRef(null);
  const cancelRef = useRef(null);
  const openerRef = useRef(null);
  const titleId = useId();
  const bodyId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      openerRef.current = document.activeElement;
      dialog.showModal();
      cancelRef.current?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
      openerRef.current?.focus?.();
    }
  }, [open]);

  // Escape fires "cancel" on the dialog; the parent decides whether it closes.
  const handleCancel = (event) => {
    event.preventDefault();
    if (!busy) onCancel();
  };

  return (
    <dialog
      ref={ref}
      className={styles.dialog}
      aria-labelledby={titleId}
      aria-describedby={bodyId}
      onCancel={handleCancel}
    >
      <h2 id={titleId} className={styles.title}>
        {title}
      </h2>
      <div id={bodyId} className={styles.body}>
        {children}
      </div>
      {error && (
        <Banner tone="danger" className={styles.error}>
          {error}
        </Banner>
      )}
      <div className={styles.actions}>
        <Button ref={cancelRef} variant="secondary" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
        <Button variant={danger ? "dangerSolid" : "primary"} loading={busy} loadingLabel={busyLabel} onClick={onConfirm}>
          {confirmLabel}
        </Button>
      </div>
    </dialog>
  );
}
