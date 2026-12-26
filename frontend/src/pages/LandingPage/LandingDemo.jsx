import { useState } from "react";

import styles from "./LandingPage.module.css";

/*
 * A worked example for the landing page: a made-up resume and three made-up jobs. Pick a job to
 * see which of its skills the resume shows; pick a skill to see the line it came from.
 * Everything is static data in this file; nothing is sent anywhere.
 */

// Each line is text with [phrase, skill] pairs: the phrase is the evidence for that skill.
const LINES = [
  ["Built a ", ["React", "React"], " and ", ["TypeScript", "TypeScript"], " dashboard used by 40 support staff"],
  ["Connected the checkout flow to three ", ["REST APIs", "REST APIs"], " and covered it with ", ["Jest tests", "Jest"]],
  ["Turned ", ["Figma designs", "Figma"], " into responsive ", ["CSS layouts", "CSS"]],
  ["Fixed ", ["keyboard and screen reader issues", "Accessibility"], " across the sign-up form"],
  ["Reviewed pull requests and kept a clean ", ["Git history", "Git"]],
];

const JOBS = [
  { title: "Frontend developer", skills: ["React", "TypeScript", "CSS", "REST APIs", "Git", "Jest", "Accessibility", "GraphQL"] },
  { title: "UI engineer", skills: ["React", "CSS", "Figma", "Accessibility", "Storybook", "Design tokens"] },
  { title: "Full-stack developer", skills: ["React", "TypeScript", "REST APIs", "Git", "Node.js", "PostgreSQL", "Docker"] },
];

const FOUND = new Set(LINES.flat().filter(Array.isArray).map(([, skill]) => skill));

export function LandingDemo() {
  const [jobIndex, setJobIndex] = useState(0);
  const [picked, setPicked] = useState("Accessibility");
  const job = JOBS[jobIndex];
  const have = job.skills.filter((s) => FOUND.has(s));
  const missing = job.skills.filter((s) => !FOUND.has(s));
  const current = have.includes(picked) ? picked : have[0];

  return (
    <div className={styles.demo}>
      <div className={styles.jobs} role="group" aria-label="Sample jobs">
        {JOBS.map((j, i) => {
          const n = j.skills.filter((s) => FOUND.has(s)).length;
          return (
            <button key={j.title} type="button" aria-pressed={i === jobIndex} onClick={() => setJobIndex(i)}>
              <span className={styles.jobCount}>
                {n}
                <span className={styles.jobOf}>/{j.skills.length}</span>
              </span>
              <span className="visually-hidden"> skills, </span>
              {j.title}
            </button>
          );
        })}
      </div>

      <div className={styles.panes}>
        <div className={styles.resume}>
          <p className={styles.paneName}>Alex Rivera</p>
          <p className={styles.paneRole}>Frontend developer · sample resume</p>
          <ul className={styles.lines}>
            {LINES.map((line, i) => {
              const relevant = line.some((part) => Array.isArray(part) && job.skills.includes(part[1]));
              return (
                <li key={i} className={relevant ? styles.lineOn : undefined}>
                  {line.map((part, k) =>
                    Array.isArray(part) ? (
                      <mark
                        key={k}
                        className={
                          part[1] === current ? styles.pick : job.skills.includes(part[1]) ? styles.hit : styles.plain
                        }
                      >
                        {part[0]}
                      </mark>
                    ) : (
                      part
                    ),
                  )}
                </li>
              );
            })}
          </ul>
        </div>

        <div className={styles.result} aria-live="polite">
          <p className={styles.paneName}>{job.title}</p>
          <p className={styles.paneRole}>
            {have.length} of {job.skills.length} skills found in the resume
          </p>
          <p className={styles.chipsLabel}>On the resume</p>
          <div className={styles.chips}>
            {have.map((s) => (
              <button key={s} type="button" aria-pressed={s === current} onClick={() => setPicked(s)}>
                {s}
              </button>
            ))}
          </div>
          <p className={styles.chipsLabel}>Not on the resume</p>
          <ul className={styles.chips}>
            {missing.map((s) => (
              <li key={s} className={styles.missing}>
                {s}
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className={styles.demoNote}>A sample resume and sample jobs. Pick a skill to see the line it came from.</p>
    </div>
  );
}
