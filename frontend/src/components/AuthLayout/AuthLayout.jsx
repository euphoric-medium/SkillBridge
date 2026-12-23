import { Wordmark } from "@/components/Wordmark/Wordmark";
import styles from "./AuthLayout.module.css";

const STEPS = [
  ["Upload your resume", "A text-based PDF or a DOCX file."],
  ["Check what we read", "Review the skills, experience and education we found, and correct anything we got wrong."],
  ["See ranked matches", "Each job shows the skills that match, the ones missing, and the lines of your resume behind them."],
];

/**
 * Public entry layout (design system §10.1). Wide screens: the product statement
 * and steps on the left, the form panel on the right. Narrow screens: statement,
 * then the form, then the steps, in the same order as the markup.
 */
export function AuthLayout({ children }) {
  return (
    <main className={styles.page}>
      <div className={styles.intro}>
        <Wordmark />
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
