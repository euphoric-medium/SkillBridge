/** Joins class names, skipping falsy values: cx("a", ok && "b"). */
export function cx(...names) {
  return names.filter(Boolean).join(" ");
}
