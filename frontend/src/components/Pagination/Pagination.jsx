import { CaretLeft, CaretRight } from "@phosphor-icons/react";

import { Button } from "@/components/Button/Button";
import styles from "./Pagination.module.css";

/** Previous / Page n of m / Next. Nothing when everything fits on one page. */
export function Pagination({ page, pages, onPage, label = "Pages of results" }) {
  if (pages <= 1) return null;
  return (
    <nav className={styles.pagination} aria-label={label}>
      <Button variant="secondary" icon={CaretLeft} disabled={page <= 1} onClick={() => onPage(page - 1)}>
        Previous
      </Button>
      <p className={styles.pageNote} aria-live="polite">
        Page {page} of {pages}
      </p>
      <Button variant="secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        Next
        <CaretRight size={20} aria-hidden="true" />
      </Button>
    </nav>
  );
}
