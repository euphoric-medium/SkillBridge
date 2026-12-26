import { CircleNotch } from "@phosphor-icons/react";
import { useEffect, useState } from "react";

import { onSlowRequests } from "@/api/client";
import styles from "./WakeNotice.module.css";

/**
 * Shown while any request has been waiting for more than a few seconds. On the free host the
 * server sleeps when idle, and the first request after that can take up to a minute.
 */
export function WakeNotice() {
  const [slow, setSlow] = useState(false);
  useEffect(() => onSlowRequests(setSlow), []);
  return (
    <div className={styles.region} role="status">
      {slow && (
        <p className={styles.notice}>
          <CircleNotch size={16} aria-hidden="true" className={styles.spinner} />
          This is taking longer than usual. The server sleeps when nobody has used it for a while and can take up to a
          minute to start.
        </p>
      )}
    </div>
  );
}
