import { ArrowLeft, ArrowSquareOut, CircleNotch } from "@phosphor-icons/react";
import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router";

import { getJob } from "@/api/jobs";
import { useAuth } from "@/auth/AuthProvider";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { MatchingStrip } from "@/features/jobs/MatchingStrip";
import {
  categoryLabel,
  descriptionBlocks,
  employmentLabel,
  experienceLabel,
  placeLabel,
  postedLabel,
} from "@/features/jobs/jobDisplay";
import { formatDateTime } from "@/features/resumes/resumeDisplay";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./JobPage.module.css";

/** One job. status: loading | ready | notFound | error. */
function useJob(id) {
  const { token } = useAuth();
  const [state, setState] = useState({ status: "loading", job: null, error: null });

  const load = useCallback(
    async (signal) => {
      setState({ status: "loading", job: null, error: null });
      try {
        setState({ status: "ready", job: await getJob(token, id, signal), error: null });
      } catch (error) {
        if (error?.name === "AbortError" || error?.status === 401) return;
        // 404: gone or closed; 422: a malformed id. Both read as "not found".
        if (error.status === 404 || error.status === 422) setState({ status: "notFound", job: null, error: null });
        else setState({ status: "error", job: null, error: error.message });
      }
    },
    [token, id],
  );

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  return { ...state, retry: () => load() };
}

function SkillList({ id, title, note, skills }) {
  return (
    <section className={styles.skillGroup} aria-labelledby={id}>
      <h3 id={id} className={styles.skillTitle}>
        {title} <span className={styles.count}>({skills.length})</span>
      </h3>
      <p className={styles.skillNote}>{note}</p>
      {skills.length === 0 ? (
        <p className={styles.none}>None listed.</p>
      ) : (
        <ul className={styles.skills}>
          {skills.map((name) => (
            <li key={name} className={styles.skill}>
              {name}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Apply({ job }) {
  if (job.is_sample) {
    return (
      <p className={styles.applyNote}>
        This is a sample listing made up for demonstration, so there&rsquo;s nothing to apply to.
      </p>
    );
  }
  if (!job.application_url) {
    return <p className={styles.applyNote}>This listing has no application link.</p>;
  }
  return (
    <a href={job.application_url} target="_blank" rel="noopener noreferrer" className={styles.apply}>
      Apply{job.source_name ? ` on ${job.source_name}` : ""}
      <ArrowSquareOut size={20} aria-hidden="true" />
      <span className="visually-hidden"> (opens in a new tab)</span>
    </a>
  );
}

function JobDetail({ job }) {
  const posted = postedLabel(job.posted_at);
  const blocks = descriptionBlocks(job);
  return (
    <article className={styles.article} aria-labelledby="job-title">
      <header className={styles.head}>
        <h1 id="job-title" className={styles.title}>
          {job.title}
        </h1>
        <p className={styles.company}>{job.company_name}</p>
        {job.is_sample && (
          <Banner tone="warning" className={styles.sampleBanner}>
            Sample listing: the company and role are made up to show how SkillBridge works. It isn&rsquo;t a real
            vacancy.
          </Banner>
        )}
        <dl className={styles.facts}>
          <div className={styles.fact}>
            <dt>Location</dt>
            <dd>{placeLabel(job)}</dd>
          </div>
          <div className={styles.fact}>
            <dt>Experience</dt>
            <dd>{experienceLabel(job.experience_level)}</dd>
          </div>
          <div className={styles.fact}>
            <dt>Type</dt>
            <dd>{employmentLabel(job.employment_type)}</dd>
          </div>
          <div className={styles.fact}>
            <dt>Category</dt>
            <dd>{categoryLabel(job.category)}</dd>
          </div>
        </dl>
        <div className={styles.applyRow}>
          <Apply job={job} />
        </div>
      </header>

      <section className={styles.section} aria-labelledby="skills-heading">
        <h2 id="skills-heading" className={styles.sectionTitle}>
          Skills
        </h2>
        <div className={styles.skillColumns}>
          <SkillList
            id="required-heading"
            title="Required"
            note="The employer expects these."
            skills={job.required_skills}
          />
          <SkillList
            id="preferred-heading"
            title="Preferred"
            note="Good to have, not essential."
            skills={job.preferred_skills}
          />
        </div>
      </section>

      <section className={styles.section} aria-labelledby="description-heading">
        <h2 id="description-heading" className={styles.sectionTitle}>
          About the role
        </h2>
        <div className={styles.description}>
          {blocks.map((block, i) =>
            block.type === "list" ? (
              <ul key={i}>
                {block.items.map((item, j) => (
                  <li key={j}>{item}</li>
                ))}
              </ul>
            ) : (
              <p key={i}>{block.text}</p>
            ),
          )}
        </div>
      </section>

      <p className={styles.note}>
        {posted && (
          <>
            <time dateTime={job.posted_at}>{posted}</time> ·{" "}
          </>
        )}
        {job.source_name ? `source: ${job.source_name}` : "source not given"} · updated{" "}
        <time dateTime={job.updated_at}>{formatDateTime(job.updated_at)}</time>
      </p>
    </article>
  );
}

/** /jobs/:jobId: the full listing, with the way back to the list it was opened from. */
export default function JobPage() {
  const { jobId } = useParams();
  const location = useLocation();
  const { status, job, error, retry } = useJob(jobId);
  useDocumentTitle(status === "ready" ? `${job.title} · ${job.company_name}` : status === "notFound" ? "Job not found" : "Job");

  // Back to the same search, filters and page (kept in the list's URL); only our own "?…" strings are trusted.
  // Opened from matches or a past run: go back there instead (only our own "/matches…" and "/history/…" paths are trusted).
  const from = location.state?.from;
  const fromMatches = location.state?.fromMatches;
  const toMatches =
    typeof fromMatches === "string" && (fromMatches.startsWith("/matches") || fromMatches.startsWith("/history/")) ? fromMatches : null;
  const back = toMatches ?? (typeof from === "string" && from.startsWith("?") ? `/jobs${from}` : "/jobs");

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <Link to={back} className={styles.back}>
          <ArrowLeft size={16} aria-hidden="true" />
          {toMatches ? (toMatches.startsWith("/history/") ? "Back to this past run" : "Back to your matches") : "Back to jobs"}
        </Link>

        {status === "loading" && (
          <p className={styles.loading} role="status">
            <CircleNotch size={20} aria-hidden="true" className={styles.spinner} />
            Loading this job…
          </p>
        )}

        {status === "notFound" && (
          <>
            <h1 className={styles.title}>Job not found</h1>
            <p className={styles.text}>
              This listing may have closed, or the link is wrong. <Link to="/jobs">Browse open jobs</Link>
            </p>
          </>
        )}

        {status === "error" && (
          <div className={styles.state}>
            <Banner tone="danger">We couldn&rsquo;t load this job. {error}</Banner>
            <Button variant="secondary" onClick={retry}>
              Try again
            </Button>
          </div>
        )}

        {status === "ready" && (
          <>
            <JobDetail job={job} />
            <div className={styles.strip}>
              <MatchingStrip />
            </div>
          </>
        )}
      </main>
    </>
  );
}
