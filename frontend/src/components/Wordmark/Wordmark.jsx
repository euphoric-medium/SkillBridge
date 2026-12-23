import { Link } from "react-router";

import { cx } from "@/lib/cx";
import styles from "./Wordmark.module.css";

/** Interim text wordmark (no logo yet). Rendered as a link when `to` is given. */
export function Wordmark({ to, className }) {
  const content = "SkillBridge";
  if (to) {
    return (
      <Link to={to} className={cx(styles.wordmark, styles.link, className)} aria-label="SkillBridge home">
        {content}
      </Link>
    );
  }
  return <span className={cx(styles.wordmark, className)}>{content}</span>;
}
