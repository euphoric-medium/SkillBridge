import { Link } from "react-router";

import { ThemeToggle } from "@/components/ThemeToggle/ThemeToggle";
import { Wordmark } from "@/components/Wordmark/Wordmark";
import { LandingDemo } from "./LandingDemo";
import styles from "./LandingPage.module.css";

const STEPS = [
  ["Upload your resume", "Use a text-based PDF or a DOCX file."],
  ["Check what we read", "Review the skills, experience and education we found, and correct anything we got wrong."],
  ["See ranked matches", "Open any job to see what fits, what's missing, and the evidence for both."],
];

/** The public front page for signed-out visitors: what SkillBridge does, shown with a worked example. */
export default function LandingPage() {
  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div className={styles.wrap}>
          <Wordmark to="/" className={styles.logo} />
          <nav className={styles.nav} aria-label="Main">
            <a href="#how">How it works</a>
            <a href="#privacy">Privacy</a>
          </nav>
          <ThemeToggle className={styles.theme} />
          <Link to="/sign-in" className={styles.signIn}>
            Sign in
          </Link>
        </div>
      </header>

      <main>
        <section className={`${styles.wrap} ${styles.hero}`}>
          <div>
            <h1 className={styles.headline}>See which tech jobs fit your resume, and why.</h1>
            <p className={styles.lead}>
              Get a ranked list of jobs. Each one shows the skills you have, the skills you&rsquo;re missing, and the
              lines of your resume behind the match.
            </p>
            <div className={styles.cta}>
              <Link to="/register" className={styles.button}>
                Create a free account
              </Link>
              <a href="#demo" className={styles.textLink}>
                Try the sample
              </a>
            </div>
            <p className={styles.note}>
              Then upload a PDF or DOCX. Your resume stays private to your account and is not sent to an outside AI
              service.
            </p>
          </div>
          <div id="demo" className={styles.demoWrap}>
            <LandingDemo />
          </div>
        </section>

        <section id="how" className={styles.how} aria-labelledby="how-title">
          <div className={styles.wrap}>
            <h2 id="how-title" className={styles.sectionTitle}>
              From resume to ranked jobs
            </h2>
            <ol className={styles.steps}>
              {STEPS.map(([title, text], i) => (
                <li key={title}>
                  <span className={styles.stepNumber} aria-hidden="true">
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <h3 className={styles.stepTitle}>{title}</h3>
                  <p className={styles.stepText}>{text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="privacy" className={styles.privacy} aria-labelledby="privacy-title">
          <div className={`${styles.wrap} ${styles.privacyInner}`}>
            <h2 id="privacy-title" className={styles.sectionTitle}>
              Your resume stays yours
            </h2>
            <ul className={styles.privacyList}>
              <li>It&rsquo;s private to your account, and you can delete it, or your whole account, at any time.</li>
              <li>It&rsquo;s read and matched on SkillBridge&rsquo;s own servers.</li>
              <li>It isn&rsquo;t sent to an outside AI service.</li>
            </ul>
          </div>
        </section>

        <section className={`${styles.wrap} ${styles.end}`}>
          <div>
            <h2 className={styles.sectionTitle}>Find out where you fit</h2>
            <p className={styles.endText}>All you need is your current resume.</p>
          </div>
          <Link to="/register" className={styles.button}>
            Create a free account
          </Link>
        </section>
      </main>

      <footer className={styles.footer}>
        <div className={styles.wrap}>
          SkillBridge · scores measure how well a resume fits a job&rsquo;s description and skills, not the chance of
          being hired.
        </div>
      </footer>
    </div>
  );
}
