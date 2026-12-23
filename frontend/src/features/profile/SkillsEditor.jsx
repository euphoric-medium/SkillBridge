import { ArrowCounterClockwise, Check, Plus, X } from "@phosphor-icons/react";
import { useEffect, useId, useRef, useState } from "react";

import { Button } from "@/components/Button/Button";
import { FormField } from "@/components/FormField/FormField";
import { EvidenceLegend, SkillChip } from "@/components/SkillChip/SkillChip";
import { PROVENANCE } from "./draft";
import styles from "./ProfileSections.module.css";

const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const sameName = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase();

/**
 * Skills: suggestions to accept or reject, then the skills matching will use.
 * `skills` is the draft list (everything that will be sent). `rejected` holds the
 * suggestions turned down in this visit, so they can be brought back.
 */
export function SkillsEditor({ skills, rejected, errors, disabled, onChange, onRejectedChange }) {
  const addId = useId();
  const [newName, setNewName] = useState("");
  const [addError, setAddError] = useState(null);
  // Accept, Reject and Remove take their own button away: focus then moves to the
  // same place in the list (the next item), or to the list's heading when it is empty.
  const sectionRef = useRef(null);
  const [refocus, setRefocus] = useState(null);

  useEffect(() => {
    if (!refocus) return;
    const root = sectionRef.current;
    const targets = root?.querySelectorAll(refocus.selector) ?? [];
    const target = targets[Math.min(refocus.index, targets.length - 1)] ?? document.getElementById(refocus.fallback);
    target?.focus();
    setRefocus(null);
  }, [refocus]);

  const suggestions = skills.filter((s) => s.provenance === PROVENANCE.INFERRED);
  const counted = skills.filter((s) => s.provenance !== PROVENANCE.INFERRED);

  const setProvenance = (name, provenance) =>
    onChange(skills.map((s) => (s.name === name ? { ...s, provenance } : s)));

  const suggestionFocus = (skill) =>
    setRefocus({
      selector: "[data-accept]",
      index: suggestions.findIndex((s) => s.name === skill.name),
      fallback: "your-skills-heading",
    });

  function accept(skill) {
    setProvenance(skill.name, PROVENANCE.ACCEPTED);
    suggestionFocus(skill);
  }

  function reject(skill) {
    suggestionFocus(skill);
    onChange(skills.filter((s) => s.name !== skill.name));
    onRejectedChange([...rejected, skill]);
  }

  function restore(skill) {
    onRejectedChange(rejected.filter((s) => s.name !== skill.name));
    onChange([...skills, { ...skill, provenance: PROVENANCE.INFERRED }]);
  }

  function remove(skill) {
    setRefocus({
      selector: "[data-remove]",
      index: counted.findIndex((s) => s.name === skill.name),
      fallback: `${addId}-skill`,
    });
    // An accepted suggestion goes back to the suggestions rather than disappearing.
    if (skill.provenance === PROVENANCE.ACCEPTED) setProvenance(skill.name, PROVENANCE.INFERRED);
    else onChange(skills.filter((s) => s.name !== skill.name));
  }

  function add() {
    const name = newName.trim().replace(/\s+/g, " ");
    if (!name) {
      setAddError("Type the skill's name first.");
      return;
    }
    if (name.length > 100) {
      setAddError("Keep a skill name to 100 characters or fewer.");
      return;
    }
    const existing = skills.find((s) => sameName(s.name, name));
    if (existing) {
      if (existing.provenance === PROVENANCE.INFERRED) {
        setProvenance(existing.name, PROVENANCE.ACCEPTED); // typing a suggestion's name accepts it
        setNewName("");
        setAddError(null);
        return;
      }
      setAddError(`${existing.name} is already in your skills.`);
      return;
    }
    const turnedDown = rejected.find((s) => sameName(s.name, name));
    if (turnedDown) {
      onRejectedChange(rejected.filter((s) => s !== turnedDown));
      onChange([...skills, { ...turnedDown, provenance: PROVENANCE.ACCEPTED }]);
    } else {
      onChange([...skills, { name, provenance: PROVENANCE.ADDED, reason: null, inferredFrom: [] }]);
    }
    setNewName("");
    setAddError(null);
  }

  const skillError = (skill) => errors[`skills.${skill.name.toLowerCase()}`];

  return (
    <section ref={sectionRef} className={styles.section} aria-labelledby="skills-heading">
      <div className={styles.sectionHead}>
        <h2 id="skills-heading" className={styles.sectionTitle}>
          Skills
        </h2>
        <p className={styles.sectionNote}>
          {plural(counted.length, "skill")} used for matching
          {suggestions.length > 0 && <> · {plural(suggestions.length, "suggestion")} to review</>}
        </p>
      </div>

      {errors.skills && <p className={styles.sectionError}>{errors.skills}</p>}

      {suggestions.length > 0 && (
        <div className={styles.tray} aria-labelledby="suggestions-heading">
          <h3 id="suggestions-heading" className={styles.subTitle}>
            Suggested from your resume
          </h3>
          <p className={styles.trayNote}>
            SkillBridge guessed these from other skills you listed. They aren&rsquo;t used for matching until you
            accept them.
          </p>
          <ul className={styles.suggestions}>
            {suggestions.map((skill) => (
              <li key={skill.name} className={styles.suggestion}>
                <div className={styles.suggestionText}>
                  <SkillChip name={skill.name} provenance={skill.provenance} invalid={Boolean(skillError(skill))} />
                  {(skill.reason || skill.inferredFrom.length > 0) && (
                    <p className={styles.reason}>
                      {skill.reason}
                      {skill.inferredFrom.length > 0 && (
                        <span className={styles.basis}> Based on: {skill.inferredFrom.join(", ")}.</span>
                      )}
                    </p>
                  )}
                  {skillError(skill) && <p className={styles.fieldError}>{skillError(skill)}</p>}
                </div>
                <div className={styles.suggestionActions}>
                  <Button
                    variant="secondary"
                    icon={Check}
                    className={styles.small}
                    disabled={disabled}
                    data-accept=""
                    onClick={() => accept(skill)}
                    aria-label={`Accept ${skill.name}`}
                  >
                    Accept
                  </Button>
                  <Button
                    variant="secondary"
                    icon={X}
                    className={styles.small}
                    disabled={disabled}
                    onClick={() => reject(skill)}
                    aria-label={`Reject ${skill.name}`}
                  >
                    Reject
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {rejected.length > 0 && (
        <div className={styles.rejected}>
          <p className={styles.rejectedTitle}>Rejected this time — they won&rsquo;t be saved:</p>
          <ul className={styles.rejectedList}>
            {rejected.map((skill) => (
              <li key={skill.name}>
                <span>{skill.name}</span>
                <Button
                  variant="quiet"
                  icon={ArrowCounterClockwise}
                  disabled={disabled}
                  onClick={() => restore(skill)}
                  aria-label={`Undo rejecting ${skill.name}`}
                >
                  Undo
                </Button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <h3 id="your-skills-heading" className={styles.subTitle} tabIndex={-1}>
        Your skills
      </h3>
      <EvidenceLegend className={styles.legend} />
      {counted.length === 0 ? (
        <p className={styles.emptyNote}>No skills yet. Add the ones you have below, or accept a suggestion.</p>
      ) : (
        <ul className={styles.chips} aria-label="Skills used for matching">
          {counted.map((skill) => (
            <li key={skill.name}>
              <SkillChip
                name={skill.name}
                provenance={skill.provenance}
                invalid={Boolean(skillError(skill))}
                onRemove={disabled ? undefined : () => remove(skill)}
                removeLabel={
                  skill.provenance === PROVENANCE.ACCEPTED
                    ? `Move ${skill.name} back to suggestions`
                    : `Remove ${skill.name}`
                }
              />
              {skillError(skill) && <p className={styles.fieldError}>{skillError(skill)}</p>}
            </li>
          ))}
        </ul>
      )}

      <div className={styles.addSkill}>
        <FormField
          id={`${addId}-skill`}
          label="Add a skill"
          help="Press Enter or choose Add. Skills you add count for matching."
          value={newName}
          error={addError}
          disabled={disabled}
          autoComplete="off"
          maxLength={120}
          onChange={(event) => {
            setNewName(event.target.value);
            if (addError) setAddError(null);
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              add();
            }
          }}
        />
        <Button variant="secondary" icon={Plus} className={styles.addButton} disabled={disabled} onClick={add}>
          Add
        </Button>
      </div>
    </section>
  );
}
