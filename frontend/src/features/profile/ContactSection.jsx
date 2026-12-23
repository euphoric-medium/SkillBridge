import { PencilSimple } from "@phosphor-icons/react";
import { useEffect, useState } from "react";

import { Button } from "@/components/Button/Button";
import { FormField } from "@/components/FormField/FormField";
import { cx } from "@/lib/cx";
import styles from "./ProfileSections.module.css";

const FIELDS = [
  { name: "name", label: "Name", autoComplete: "name" },
  { name: "email", label: "Email", type: "email", autoComplete: "email" },
  { name: "phone", label: "Phone", type: "tel", autoComplete: "tel", help: "Like +91 98765 43210." },
  { name: "linkedin", label: "LinkedIn", type: "url", help: "The full link to your profile." },
  { name: "github", label: "GitHub", type: "url", help: "The full link to your profile." },
  { name: "other_links", label: "Other links", multiline: true, rows: 2, help: "One link per line, such as a portfolio." },
];

/** Summary and contact details: kept with the profile, never used for matching. */
export function ContactSection({ summary, personal, errors, disabled, onSummaryChange, onPersonalChange }) {
  const own = Object.keys(errors).some((key) => key === "summary" || key.startsWith("personal."));
  const [editing, setEditing] = useState(false);
  const [focusTarget, setFocusTarget] = useState(null);
  const open = editing || own;

  useEffect(() => {
    if (!focusTarget) return;
    document.getElementById(focusTarget)?.focus();
    setFocusTarget(null);
  }, [focusTarget]);

  function toggle() {
    setEditing(!open);
    setFocusTarget(open ? "contact-edit" : "contact-summary");
  }

  return (
    <section className={styles.section} aria-labelledby="contact-heading">
      <div className={styles.sectionHead}>
        <h2 id="contact-heading" className={styles.sectionTitle}>
          Summary and contact details
        </h2>
        <Button
          variant="quiet"
          icon={PencilSimple}
          id="contact-edit"
          aria-expanded={open}
          aria-controls={open ? "contact-form" : undefined}
          disabled={disabled}
          onClick={toggle}
        >
          {open ? "Done" : "Edit"}{" "}
          <span className="visually-hidden">summary and contact details</span>
        </Button>
      </div>
      <p className={styles.trayNote}>Not used for matching. Jobs are matched on your skills, experience, projects and education only.</p>

      {open ? (
        <div className={styles.entryForm} id="contact-form">
          <FormField
            id="contact-summary"
            label="Summary"
            multiline
            rows={4}
            maxLength={3000}
            value={summary}
            error={errors.summary}
            disabled={disabled}
            onChange={(event) => onSummaryChange(event.target.value)}
          />
          {FIELDS.map((field) => (
            <FormField
              key={field.name}
              id={`contact-${field.name}`}
              label={field.label}
              type={field.type}
              help={field.help}
              multiline={field.multiline}
              rows={field.rows}
              autoComplete={field.autoComplete ?? "off"}
              value={personal[field.name]}
              error={errors[`personal.${field.name}`]}
              disabled={disabled}
              onChange={(event) => onPersonalChange({ ...personal, [field.name]: event.target.value })}
            />
          ))}
        </div>
      ) : (
        <dl className={styles.details}>
          <div className={cx(styles.detailRow, styles.detailWide)}>
            <dt>Summary</dt>
            <dd>{summary.trim() || <span className={styles.missing}>Not given</span>}</dd>
          </div>
          {FIELDS.map((field) => {
            const value = personal[field.name].trim();
            return (
              <div key={field.name} className={styles.detailRow}>
                <dt>{field.label}</dt>
                <dd className={field.type === "url" || field.name === "other_links" ? styles.breakable : undefined}>
                  {value ? value.split("\n").filter(Boolean).join(", ") : <span className={styles.missing}>Not given</span>}
                </dd>
              </div>
            );
          })}
        </dl>
      )}
    </section>
  );
}
