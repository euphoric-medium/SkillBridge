import styles from "./RelevanceMeter.module.css";

/** The match tiers (quality-1), weakest first. The level is the number of filled segments. */
const TIERS = {
  weak: { level: 1, label: "Weak match" },
  partial: { level: 2, label: "Partial match" },
  strong: { level: 3, label: "Strong match" },
};
const SEGMENTS = 3;

/**
 * S4: a short meter of equal segments plus the tier in words (design doc 9.6).
 * One fill colour; the level is the count of filled segments, and the words carry the meaning,
 * so it reads the same without colour. Nothing is drawn for an unknown tier.
 */
export function RelevanceMeter({ tier }) {
  const t = TIERS[tier];
  if (!t) return null;
  return (
    <span className={styles.meter}>
      <span className={styles.segments} aria-hidden="true">
        {Array.from({ length: SEGMENTS }, (_, i) => (
          <span key={i} className={i < t.level ? styles.filled : styles.empty} />
        ))}
      </span>
      <span className={styles.label} data-tier={tier}>
        {t.label}
      </span>
    </span>
  );
}
