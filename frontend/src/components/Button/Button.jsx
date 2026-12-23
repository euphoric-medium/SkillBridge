import { CircleNotch } from "@phosphor-icons/react";

import { cx } from "@/lib/cx";
import styles from "./Button.module.css";

/**
 * variant: "primary" (ink, one per view) | "secondary" | "quiet" | "danger" | "dangerSolid".
 * While `loading`, the button stays focusable but ignores clicks (aria-disabled),
 * and shows `loadingLabel` with a spinner, so the action can't be sent twice.
 */
export function Button({
  variant = "primary",
  type = "button",
  loading = false,
  loadingLabel,
  icon: Icon,
  className,
  children,
  onClick,
  ...rest
}) {
  const handleClick = (event) => {
    if (loading) {
      event.preventDefault();
      return;
    }
    onClick?.(event);
  };
  return (
    <button
      type={type}
      className={cx(styles.button, styles[variant], className)}
      aria-disabled={loading || undefined}
      aria-busy={loading || undefined}
      onClick={handleClick}
      {...rest}
    >
      {loading ? (
        <CircleNotch className={styles.spinner} size={20} aria-hidden="true" />
      ) : (
        Icon && <Icon size={20} aria-hidden="true" />
      )}
      <span>{loading && loadingLabel ? loadingLabel : children}</span>
    </button>
  );
}
