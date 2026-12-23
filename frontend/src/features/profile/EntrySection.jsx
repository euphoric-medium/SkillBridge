import { PencilSimple, Plus, Trash } from "@phosphor-icons/react";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/Button/Button";
import { FormField } from "@/components/FormField/FormField";
import { cx } from "@/lib/cx";
import { emptyEntry } from "./draft";
import { entryErrors } from "./errors";
import { SECTION_CONFIG } from "./sections";
import styles from "./ProfileSections.module.css";

const splitLines = (value) => value.split("\n").map((v) => v.trim()).filter(Boolean);

function originNote(entry) {
  if (entry.id === null || entry.origin === "candidate") return "Added by you";
  if (entry.edited) return "Edited by you";
  return null;
}

function EntryView({ entry, config }) {
  const { title, meta, lines, tags, tagLabel, links } = config.summarize(entry);
  const points = splitLines(lines ?? "");
  const linkList = splitLines(links ?? "");
  return (
    <div className={styles.entryView}>
      <h3 className={styles.entryTitle}>{title}</h3>
      {meta && <p className={styles.entryMeta}>{meta}</p>}
      {points.length > 0 && (
        <ul className={styles.points}>
          {points.map((point, i) => (
            <li key={i}>{point}</li>
          ))}
        </ul>
      )}
      {tags && (
        <p className={styles.entryTags}>
          <span className={styles.tagLabel}>{tagLabel}:</span> {tags}
        </p>
      )}
      {linkList.length > 0 && <p className={cx(styles.entryTags, styles.mono)}>{linkList.join("  ·  ")}</p>}
    </div>
  );
}

function EntryRow({ section, entry, open, errors, disabled, onToggle, onChange, onRemove }) {
  const config = SECTION_CONFIG[section];
  const own = entryErrors(errors, section, entry.key);
  const hasErrors = Object.keys(own).length > 0;
  const note = originNote(entry);
  const base = `${section}-${entry.key}`;
  const { title } = config.summarize(entry);

  return (
    <li className={cx(styles.entry, hasErrors && styles.entryInvalid)}>
      <div className={styles.entryHead}>
        {open ? (
          <h3 className={styles.entryTitle} id={`${base}-heading`}>
            {entry.id === null ? `New ${config.singular}` : `Editing: ${title}`}
          </h3>
        ) : (
          <EntryView entry={entry} config={config} />
        )}
        <div className={styles.entryActions}>
          {note && <span className={styles.originNote}>{note}</span>}
          <Button
            variant="quiet"
            icon={PencilSimple}
            id={`${base}-edit`}
            aria-expanded={open}
            aria-controls={open ? `${base}-form` : undefined}
            aria-label={open ? `Done editing ${title}` : `Edit ${title}`}
            disabled={disabled}
            onClick={onToggle}
          >
            {open ? "Done" : "Edit"}
          </Button>
          <Button variant="quiet" icon={Trash} aria-label={`Remove ${title}`} disabled={disabled} onClick={onRemove}>
            Remove
          </Button>
        </div>
      </div>

      {own.entry && (
        <p className={styles.fieldError} id={`${base}-error`}>
          {own.entry}
        </p>
      )}

      {open && (
        <div className={styles.entryForm} id={`${base}-form`} role="group" aria-labelledby={`${base}-heading`}>
          {config.fields.map((field) => (
            <FormField
              key={field.name}
              id={`${base}-${field.name}`}
              className={field.half ? styles.half : undefined}
              label={field.label}
              help={field.help}
              multiline={field.multiline}
              rows={field.rows}
              inputMode={field.inputMode}
              value={entry[field.name]}
              error={own[field.name]}
              disabled={disabled}
              onChange={(event) => onChange({ ...entry, [field.name]: event.target.value })}
            />
          ))}
        </div>
      )}
    </li>
  );
}

/** One of experience, projects, education, certifications: ruled rows, each editable in place. */
export function EntrySection({ section, entries, errors, disabled, onChange }) {
  const config = SECTION_CONFIG[section];
  const [openKeys, setOpenKeys] = useState(() => new Set());
  const [focusTarget, setFocusTarget] = useState(null);
  const addRef = useRef(null);

  useEffect(() => {
    if (!focusTarget) return;
    (focusTarget === "add" ? addRef.current : document.getElementById(focusTarget))?.focus();
    setFocusTarget(null);
  }, [focusTarget]);

  const isOpen = (entry) =>
    openKeys.has(entry.key) || Object.keys(entryErrors(errors, section, entry.key)).length > 0;

  function toggle(entry) {
    const next = new Set(openKeys);
    if (isOpen(entry)) {
      next.delete(entry.key);
      setFocusTarget(`${section}-${entry.key}-edit`);
    } else {
      next.add(entry.key);
      setFocusTarget(`${section}-${entry.key}-${config.fields[0].name}`);
    }
    setOpenKeys(next);
  }

  function add() {
    const entry = emptyEntry(section);
    onChange([...entries, entry]);
    setOpenKeys(new Set(openKeys).add(entry.key));
    setFocusTarget(`${section}-${entry.key}-${config.fields[0].name}`);
  }

  function remove(entry) {
    const index = entries.indexOf(entry);
    const rest = entries.filter((e) => e !== entry);
    onChange(rest);
    const next = rest[index] ?? rest[index - 1];
    setFocusTarget(next ? `${section}-${next.key}-edit` : "add");
  }

  const headingId = `${section}-heading`;
  return (
    <section className={styles.section} aria-labelledby={headingId}>
      <div className={styles.sectionHead}>
        <h2 id={headingId} className={styles.sectionTitle}>
          {config.title}
        </h2>
        <p className={styles.sectionNote}>
          {entries.length === 1 ? "1 entry" : `${entries.length || "No"} entries`}
        </p>
      </div>
      {errors[section] && <p className={styles.sectionError}>{errors[section]}</p>}

      {entries.length === 0 ? (
        <p className={styles.emptyNote}>{config.empty}</p>
      ) : (
        <ul className={styles.entries}>
          {entries.map((entry) => (
            <EntryRow
              key={entry.key}
              section={section}
              entry={entry}
              open={isOpen(entry)}
              errors={errors}
              disabled={disabled}
              onToggle={() => toggle(entry)}
              onChange={(updated) => onChange(entries.map((e) => (e === entry ? updated : e)))}
              onRemove={() => remove(entry)}
            />
          ))}
        </ul>
      )}

      <Button ref={addRef} variant="quiet" icon={Plus} className={styles.addEntry} disabled={disabled} onClick={add}>
        {config.addLabel}
      </Button>
    </section>
  );
}
