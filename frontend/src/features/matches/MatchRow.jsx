import { CaretDown, CaretUp, Check, Info, LinkSimple, Minus } from "@phosphor-icons/react";
import { useId, useState } from "react";
import { Link } from "react-router";

import { RelevanceMeter } from "@/components/RelevanceMeter/RelevanceMeter";
import { EVIDENCE } from "@/components/SkillChip/SkillChip";
import { employmentLabel, experienceLabel, placeLabel } from "@/features/jobs/jobDisplay";
import { cx } from "@/lib/cx";
import {
  SCORE_HELP,
  breakdownStatement,
  coverage,
  entryGroups,
  evidenceRows,
  isRelated,
  otherLines,
  quoteLine,
  scoreNumber,
  strengthLabel,
} from "./matchDisplay";
import styles from "./MatchRow.module.css";

/** The overall score (S4): the number, the tier meter in words, and the help text. */
function Score({ score, tier }) {
  const [open, setOpen] = useState(false);
  const helpId = useId();
  return (
    <div className={styles.score}>
      <p className={styles.scoreLine}>
        <span className={styles.scoreNumber}>{scoreNumber(score)}</span>
        <span className={styles.scoreOf}>/100</span>
        <span className={styles.scoreLabel}>relevance</span>
        <button
          type="button"
          className={styles.info}
          aria-expanded={open}
          aria-controls={helpId}
          aria-label="What does this score mean?"
          onClick={() => setOpen(!open)}
        >
          <Info size={16} aria-hidden="true" />
        </button>
      </p>
      <RelevanceMeter tier={tier} />
      {open && (
        <p id={helpId} className={styles.help}>
          {SCORE_HELP}
        </p>
      )}
    </div>
  );
}

/** "Has" / "Missing" in words and icon, never colour alone. */
function SkillLine({ label, matched, missing }) {
  const count = coverage(matched, missing);
  if (!count) return null;
  return (
    <div className={styles.skillLine}>
      <p className={styles.skillCount}>
        {label}: {count}
      </p>
      <ul className={styles.skillList}>
        {matched.map((s) =>
          isRelated(s) ? (
            <li key={`m-${s.skill}`} className={styles.related}>
              <LinkSimple size={14} aria-hidden="true" />
              <span className="visually-hidden">Related match </span>
              {s.skill} <span className={styles.via}>(via {s.candidate_skill})</span>
            </li>
          ) : (
            <li key={`m-${s.skill}`} className={styles.has}>
              <Check size={14} aria-hidden="true" />
              <span className="visually-hidden">Has </span>
              {s.skill}
            </li>
          ),
        )}
        {missing.map((name) => (
          <li key={`x-${name}`} className={styles.missing}>
            <Minus size={14} aria-hidden="true" />
            <span className="visually-hidden">Missing </span>
            {name}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Preferred skills in one quiet line: the count, related matches with their source, then what's missing. */
function PreferredLine({ matched, missing }) {
  const count = coverage(matched, missing);
  if (!count) return null;
  const related = matched.filter(isRelated);
  return (
    <p className={styles.preferred}>
      Preferred skills: {count}
      {related.length > 0 && <> · {related.map((s) => `${s.skill} via ${s.candidate_skill}`).join(", ")}</>}
      {missing.length > 0 && <> · missing {missing.join(", ")}</>}
    </p>
  );
}

function Quote({ line }) {
  return (
    <blockquote className={styles.quote}>
      &ldquo;{quoteLine(line.text)}&rdquo; <span className={styles.section}>· {line.section}</span>
    </blockquote>
  );
}

/** explanation-3: one quoted line with its strength in words; other stored lines behind a disclosure. */
function SelectedEvidence({ s }) {
  const label = strengthLabel(s);
  const others = otherLines(s);
  const entries = entryGroups(s);
  return (
    <>
      {label && <p className={styles.strength}>{label}</p>}
      {s.primary_evidence && <blockquote className={styles.quote}>&ldquo;{s.primary_evidence.text}&rdquo;</blockquote>}
      {others.length > 0 && (
        <details className={styles.more}>
          <summary>Other resume lines ({others.length})</summary>
          {others.map((line, i) => (
            <Quote key={i} line={line} />
          ))}
        </details>
      )}
      {entries.resume.length > 0 && <p className={styles.entries}>Also in: {entries.resume.map((e) => e.label).join("; ")}</p>}
      {entries.added.length > 0 && (
        <p className={styles.entries}>Also in entries you added: {entries.added.map((e) => e.label).join("; ")}</p>
      )}
      {entries.edited.length > 0 && (
        <p className={styles.entries}>Also in entries you edited: {entries.edited.map((e) => e.label).join("; ")}</p>
      )}
    </>
  );
}

function Evidence({ row }) {
  if (!row.matched) return <span className={styles.notInProfile}>Not in your profile</span>;
  const s = row.explanation;
  const evidence = EVIDENCE[s.provenance];
  const Icon = evidence?.icon;
  const selected = Boolean(s.evidence_strength); // explanation-3 and later
  return (
    <div className={styles.evidence}>
      <p className={styles.provenance}>
        {Icon && <Icon size={14} aria-hidden="true" />}
        {s.provenance_label}
        {s.candidate_skill !== s.skill && <> (as &ldquo;{s.candidate_skill}&rdquo;)</>}
      </p>
      {selected && <SelectedEvidence s={s} />}
      {!selected && s.resume_evidence.map((line, i) => <Quote key={i} line={line} />)}
      {!selected && s.supporting_entries.length > 0 && (
        <p className={styles.entries}>Also in: {s.supporting_entries.map((e) => e.label).join("; ")}</p>
      )}
      {s.inferred_from.length > 0 && (
        <p className={styles.entries}>
          Inferred from {s.inferred_from.join(", ")}
          {s.inference_reason ? `: ${s.inference_reason}` : ""}
        </p>
      )}
      {!s.evidence_available && <p className={styles.entries}>No resume line or profile entry backs this up.</p>}
    </div>
  );
}

/** The backend's explanation: breakdown, the evidence table, the semantic note, uncounted suggestions. */
function Explanation({ result, id, resumeId }) {
  const ex = result.explanation;
  const rows = evidenceRows(ex);
  const breakdown = breakdownStatement(ex);
  return (
    <div id={id} className={styles.explanation}>
      {breakdown && <p className={styles.statement}>{breakdown}</p>}
      <dl className={styles.parts}>
        <div>
          <dt>Semantic similarity</dt>
          <dd>
            {ex.semantic_component.score.toFixed(1)}/100 × {Math.round(ex.semantic_component.weight * 100)}% ={" "}
            {ex.semantic_component.contribution.toFixed(1)}
          </dd>
        </div>
        <div>
          <dt>Skill match</dt>
          <dd>
            {ex.skill_component.score === null
              ? "Not available: this job lists no skills"
              : `${ex.skill_component.score.toFixed(1)}/100 × ${Math.round(ex.skill_component.weight * 100)}% = ${ex.skill_component.contribution.toFixed(1)}`}
          </dd>
        </div>
      </dl>

      {rows.length > 0 && (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <caption className="visually-hidden">Skills this job lists, and the evidence in your profile</caption>
            <thead>
              <tr>
                <th scope="col">Skill</th>
                <th scope="col">Job lists it as</th>
                <th scope="col">Your evidence</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key} className={row.matched ? undefined : styles.missingRow}>
                  <th scope="row">
                    <span className={styles.rowSkill}>
                      {!row.matched ? (
                        <Minus size={14} aria-hidden="true" />
                      ) : isRelated(row.explanation) ? (
                        <LinkSimple size={14} aria-hidden="true" />
                      ) : (
                        <Check size={14} aria-hidden="true" />
                      )}
                      {row.skill}
                    </span>
                  </th>
                  <td>{row.need}</td>
                  <td>
                    <Evidence row={row} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className={styles.statement}>{ex.semantic.statement}</p>

      {result.unconfirmed_inferred.length > 0 && (
        <p className={styles.uncounted}>
          Not counted: {result.unconfirmed_inferred.join(", ")}. SkillBridge suggested{" "}
          {result.unconfirmed_inferred.length === 1 ? "this skill" : "these skills"}, but you haven&rsquo;t accepted{" "}
          {result.unconfirmed_inferred.length === 1 ? "it" : "them"}.{" "}
          {resumeId && <Link to={`/resumes/${resumeId}/profile`}>Review your profile</Link>}
        </p>
      )}
    </div>
  );
}

/** One ranked result: a ruled row (S3) with the explanation opening inside it. */
export function MatchRow({ result, resumeId, from }) {
  const [open, setOpen] = useState(false);
  const explanationId = useId();
  const { job } = result;
  const active = job.status === "active";
  return (
    <li className={cx(styles.row, open && styles.open)}>
      <div className={styles.head}>
        <p className={styles.rank}>
          <span className="visually-hidden">Rank </span>
          {result.rank}
        </p>
        <div className={styles.main}>
          <h3 className={styles.title}>
            {active ? (
              <Link to={`/jobs/${job.id}`} state={{ fromMatches: from }} className={styles.link}>
                {job.title}
              </Link>
            ) : (
              job.title
            )}
          </h3>
          <p className={styles.meta}>
            <span className={styles.company}>{job.company_name}</span> · {placeLabel(job)} ·{" "}
            {experienceLabel(job.experience_level)} · {employmentLabel(job.employment_type)}
          </p>
          <p className={styles.tags}>
            {!active && <span className={styles.closed}>No longer open</span>}
            {job.is_sample && <span className={styles.sample}>Sample listing</span>}
          </p>
          <SkillLine label="Required skills" matched={result.matched_required} missing={result.missing_required} />
          <PreferredLine matched={result.matched_preferred} missing={result.missing_preferred} />
        </div>
        <div className={styles.side}>
          <Score score={result.hybrid_score} tier={result.match_tier} />
          <p className={styles.components}>
            Semantic {scoreNumber(result.semantic_score)} · Skills {scoreNumber(result.skill_score)}
          </p>
        </div>
      </div>

      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={explanationId}
        onClick={() => setOpen(!open)}
      >
        {open ? <CaretUp size={16} aria-hidden="true" /> : <CaretDown size={16} aria-hidden="true" />}
        {open ? "Hide the explanation" : "Why this match"}{" "}
        <span className="visually-hidden">for {job.title}</span>
      </button>
      {open && <Explanation result={result} id={explanationId} resumeId={resumeId} />}
    </li>
  );
}
