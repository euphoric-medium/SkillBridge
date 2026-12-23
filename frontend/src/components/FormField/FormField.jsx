import { useState } from "react";
import { WarningCircle } from "@phosphor-icons/react";

import { cx } from "@/lib/cx";
import styles from "./FormField.module.css";

/**
 * A labelled input. The label sits above the control (never a placeholder used
 * as a label); help and error text are tied to the input with aria-describedby.
 */
export function FormField({ id, label, help, error, type = "text", multiline = false, rows = 4, trailing, className, ref, ...inputProps }) {
  const errorId = error ? `${id}-error` : undefined;
  const helpId = help ? `${id}-help` : undefined;
  const describedBy = [errorId, helpId].filter(Boolean).join(" ") || undefined;
  const shared = {
    id,
    ref,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": describedBy,
    ...inputProps,
  };
  return (
    <div className={cx(styles.field, className)}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <div className={cx(styles.control, error && styles.invalid)}>
        {multiline ? (
          <textarea rows={rows} className={cx(styles.input, styles.textarea)} {...shared} />
        ) : (
          <input type={type} className={styles.input} {...shared} />
        )}
        {trailing}
      </div>
      {error && (
        <p id={errorId} className={styles.error}>
          <WarningCircle size={16} weight="regular" aria-hidden="true" className={styles.errorIcon} />
          <span>{error}</span>
        </p>
      )}
      {help && (
        <p id={helpId} className={styles.help}>
          {help}
        </p>
      )}
    </div>
  );
}

/** A password input with a Show/Hide toggle, useful for long passphrases. */
export function PasswordField(props) {
  const [visible, setVisible] = useState(false);
  return (
    <FormField
      {...props}
      type={visible ? "text" : "password"}
      spellCheck={false}
      autoCapitalize="none"
      trailing={
        <button
          type="button"
          className={styles.toggle}
          aria-controls={props.id}
          aria-pressed={visible}
          onClick={() => setVisible((v) => !v)}
        >
          {visible ? "Hide" : "Show"}
          <span className="visually-hidden"> password</span>
        </button>
      }
    />
  );
}
