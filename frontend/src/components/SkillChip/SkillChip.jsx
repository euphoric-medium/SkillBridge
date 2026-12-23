import { CheckCircle, PencilSimple, Question, X } from "@phosphor-icons/react";

import { cx } from "@/lib/cx";
import styles from "./SkillChip.module.css";

/**
 * Where a skill came from (design doc 9.5, S5): border style plus icon plus text, so
 * it reads without colour. `label` is the short visible text; `description` the
 * full sentence for screen readers and the tooltip.
 */
export const EVIDENCE = {
  explicit: { icon: CheckCircle, label: "From resume", description: "From your resume" },
  inferred: {
    icon: Question,
    label: "Suggested",
    description: "Inferred — not used in scoring until you accept",
  },
  inferred_accepted: { icon: CheckCircle, label: "Accepted", description: "Inferred, accepted by you" },
  candidate_added: { icon: PencilSimple, label: "Added", description: "Added by you" },
};

/**
 * One skill. With `onRemove`, a remove button follows the name; `removeLabel`
 * names it for screen readers ("Remove React").
 */
export function SkillChip({ name, provenance, showLabel = true, onRemove, removeLabel, invalid = false, className }) {
  const evidence = EVIDENCE[provenance] ?? EVIDENCE.candidate_added;
  const Icon = evidence.icon;
  return (
    <span className={cx(styles.chip, styles[provenance], invalid && styles.invalid, className)} title={evidence.description}>
      <Icon size={14} aria-hidden="true" className={styles.icon} weight={provenance === "inferred_accepted" ? "fill" : "regular"} />
      <span className={styles.name}>{name}</span>
      {showLabel ? (
        <span className={styles.label}>
          <span aria-hidden="true">· {evidence.label}</span>
          <span className="visually-hidden">({evidence.description})</span>
        </span>
      ) : (
        <span className="visually-hidden">({evidence.description})</span>
      )}
      {onRemove && (
        <button type="button" className={styles.remove} data-remove="" onClick={onRemove} aria-label={removeLabel ?? `Remove ${name}`}>
          <X size={14} aria-hidden="true" />
        </button>
      )}
    </span>
  );
}

/** The key to the four line styles, shown once above a list of chips. */
export function EvidenceLegend({ className }) {
  return (
    <ul className={cx(styles.legend, className)} aria-label="What the chip styles mean">
      {Object.entries(EVIDENCE).map(([provenance, evidence]) => {
        const Icon = evidence.icon;
        return (
          <li key={provenance} className={styles.legendItem}>
            <span className={cx(styles.swatch, styles[provenance])} aria-hidden="true">
              <Icon size={12} weight={provenance === "inferred_accepted" ? "fill" : "regular"} />
            </span>
            {evidence.description}
          </li>
        );
      })}
    </ul>
  );
}
