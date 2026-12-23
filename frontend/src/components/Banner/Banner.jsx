import { CheckCircle, Info, Warning, WarningCircle } from "@phosphor-icons/react";

import { cx } from "@/lib/cx";
import styles from "./Banner.module.css";

const ICONS = { info: Info, success: CheckCircle, warning: Warning, danger: WarningCircle };
const LABELS = { info: "Note", success: "Done", warning: "Warning", danger: "Error" };

/** A message above content. Meaning is carried by the icon and a hidden label, not colour alone. */
export function Banner({ tone = "info", children, className }) {
  const Icon = ICONS[tone];
  return (
    <div className={cx(styles.banner, styles[tone], className)} role={tone === "danger" ? "alert" : "status"}>
      <Icon size={20} aria-hidden="true" className={styles.icon} />
      <div className={styles.body}>
        <span className="visually-hidden">{LABELS[tone]}: </span>
        {children}
      </div>
    </div>
  );
}
