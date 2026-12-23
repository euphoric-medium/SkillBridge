import { cx } from "@/lib/cx";
import styles from "./StatusBadge.module.css";

/**
 * A processing state as an icon plus text (design doc 9.3). The text always carries the
 * meaning; tone only tints it. `spinning` turns the icon (not under reduced motion).
 * tone: "neutral" | "success" | "danger".
 */
export function StatusBadge({ icon: Icon, label, tone = "neutral", spinning = false, className }) {
  return (
    <span className={cx(styles.badge, styles[tone], className)}>
      <Icon size={16} aria-hidden="true" className={spinning ? styles.spinning : undefined} />
      <span>{label}</span>
    </span>
  );
}
