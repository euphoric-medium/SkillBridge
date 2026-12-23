import { CircleNotch, WarningCircle } from "@phosphor-icons/react";

import { Wordmark } from "@/components/Wordmark/Wordmark";
import styles from "./PageStatus.module.css";

/** A whole-page state: loading (checking the session) or an error with an action. */
export function PageStatus({ loading = false, title, message, action }) {
  const Icon = loading ? CircleNotch : WarningCircle;
  return (
    <main className={styles.page} aria-busy={loading || undefined}>
      <Wordmark />
      <div className={styles.body} role={loading ? "status" : "alert"}>
        <Icon size={20} aria-hidden="true" className={loading ? styles.spinner : styles.icon} />
        <div>
          <h1 className={styles.title}>{title}</h1>
          {message && <p className={styles.message}>{message}</p>}
          {action && <div className={styles.action}>{action}</div>}
        </div>
      </div>
    </main>
  );
}
