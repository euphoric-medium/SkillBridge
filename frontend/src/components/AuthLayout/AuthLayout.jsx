import { Check, Minus } from "@phosphor-icons/react";

import { RelevanceMeter } from "@/components/RelevanceMeter/RelevanceMeter";
import { ThemeToggle } from "@/components/ThemeToggle/ThemeToggle";
import { Wordmark } from "@/components/Wordmark/Wordmark";
import styles from "./AuthLayout.module.css";

const STEPS = [
  ["Upload your resume", "A text-based PDF or a DOCX file."],
  ["Check what we read", "Review the skills, experience and education we found, and correct anything we got wrong."],
  ["See ranked matches", "Each job shows the skills that match, the ones missing, and the lines of your resume behind them."],
];

/**
 * A static example of one ranked result, so a visitor sees what they will get. Fictional job
 * and resume line; nothing here is interactive or comes from the API.
 */
function SampleResult() {
  return (
    <section className={styles.sample} aria-labelledby="sample-title">
      <h2 id="sample-title" className={styles.stepsTitle}>
        What a result looks like
      </h2>
      <div className={styles.sampleRow}>
        <span className={styles.sampleRank} aria-hidden="true">
          1
        </span>
        <div className={styles.sampleMain}>
          <p className={styles.sampleTitle}>Backend Developer Intern</p>
          <p className={styles.sampleMeta}>Example listing · Pune · Internship</p>
          <p className={styles.sampleScore}>
            <span className={styles.sampleNumber}>72</span>
            <span className={styles.sampleOf}>/100 relevance</span>
          </p>
          <RelevanceMeter tier="partial" />
          <p className={styles.sampleCount}>Required skills: 2 of 3</p>
          <ul className={styles.sampleSkills}>
            <li>
              <Check size={14} aria-hidden="true" className={styles.sampleHas} />
              <span className="visually-hidden">Has </span>Python
            </li>
            <li>
              <Check size={14} aria-hidden="true" className={styles.sampleHas} />
              <span className="visually-hidden">Has </span>PostgreSQL
            </li>
            <li className={styles.sampleMissing}>
              <Minus size={14} aria-hidden="true" />
              <span className="visually-hidden">Missing </span>Docker
            </li>
          </ul>
          <p className={styles.sampleEvidence}>Appears in your project: Library Manager</p>
          <blockquote className={styles.sampleQuote}>
            &ldquo;Built REST APIs with FastAPI and PostgreSQL for a college library system.&rdquo;
          </blockquote>
        </div>
      </div>
      <p className={styles.sampleNote}>An example with a made-up job. Your results use your own resume.</p>
    </section>
  );
}

/**
 * Public entry layout (design system §10.1). Wide screens: the product statement
 * and steps on the left, the form panel on the right. Narrow screens: statement,
 * then the form, then the steps, in the same order as the markup.
 */
export function AuthLayout({ children }) {
  return (
    <main className={styles.page}>
      <div className={styles.intro}>
        <div className={styles.brandRow}>
          <Wordmark to="/" />
          <ThemeToggle />
        </div>
        <h1 className={styles.headline}>See which tech jobs fit your resume, and why.</h1>
      </div>

      <div className={styles.form}>{children}</div>

      <section className={styles.steps} aria-labelledby="how-it-works">
        <h2 id="how-it-works" className={styles.stepsTitle}>
          How it works
        </h2>
        <ol className={styles.stepList}>
          {STEPS.map(([title, text], index) => (
            <li key={title} className={styles.step}>
              <span className={styles.stepNumber} aria-hidden="true">
                {String(index + 1).padStart(2, "0")}
              </span>
              <div>
                <p className={styles.stepTitle}>{title}</p>
                <p className={styles.stepText}>{text}</p>
              </div>
            </li>
          ))}
        </ol>
        <p className={styles.privacy}>
          Your resume stays private to your account. It is read and matched on SkillBridge&rsquo;s own servers and is
          not sent to an outside AI service.
        </p>
      </section>

      <SampleResult />
    </main>
  );
}

/** The bordered form panel with its heading and an optional line below the form. */
export function AuthPanel({ title, intro, footer, children }) {
  return (
    <section className={styles.panel} aria-labelledby="auth-panel-title">
      <h2 id="auth-panel-title" className={styles.panelTitle}>
        {title}
      </h2>
      {intro && <p className={styles.panelIntro}>{intro}</p>}
      <div className={styles.panelBody}>{children}</div>
      {footer && <p className={styles.panelFooter}>{footer}</p>}
    </section>
  );
}
