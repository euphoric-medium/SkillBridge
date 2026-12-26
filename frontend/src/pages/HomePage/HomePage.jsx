import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { Banner } from "@/components/Banner/Banner";
import { DeleteAccount } from "@/features/account/DeleteAccount";
import { ResumeList } from "@/features/resumes/ResumeList";
import { ResumeUpload } from "@/features/resumes/ResumeUpload";
import { formatDate } from "@/features/resumes/resumeDisplay";
import { useResumes } from "@/features/resumes/useResumes";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./HomePage.module.css";

/** A message passed by another page (e.g. after deleting a resume), shown once. */
function useNotice() {
  const location = useLocation();
  const navigate = useNavigate();
  const [notice] = useState(location.state?.notice ?? null);
  useEffect(() => {
    // Clear it from history, so reloading the page doesn't show it again.
    if (location.state?.notice) navigate(location.pathname, { replace: true, state: null });
  }, [location, navigate]);
  return notice;
}

/** The signed-in dashboard: resumes first, then the account. */
export default function HomePage() {
  useDocumentTitle("Your dashboard");
  const { user } = useAuth();
  const resumes = useResumes();
  const notice = useNotice();

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <h1 className={styles.title}>Welcome, {user.display_name}</h1>
        <p className={styles.lead}>
          Start by uploading your resume. SkillBridge reads it into a profile of your skills and experience.
          Reviewing that profile and seeing your job matches come next.
        </p>

        {notice && (
          <Banner tone="success" className={styles.notice}>
            {notice}
          </Banner>
        )}

        <section className={styles.section} aria-labelledby="resumes-heading">
          <h2 id="resumes-heading" className={styles.sectionTitle}>
            Resumes
          </h2>
          <div className={styles.upload}>
            <ResumeUpload onUploaded={resumes.add} />
          </div>
          <ResumeList
            status={resumes.status}
            resumes={resumes.resumes}
            error={resumes.error}
            onRetry={resumes.retry}
          />
        </section>

        <section className={styles.section} aria-labelledby="account-details">
          <h2 id="account-details" className={styles.sectionTitle}>
            Account
          </h2>
          <dl className={styles.details}>
            <div className={styles.row}>
              <dt>Name</dt>
              <dd>{user.display_name}</dd>
            </div>
            <div className={styles.row}>
              <dt>Email</dt>
              <dd className={styles.wrap}>{user.email}</dd>
            </div>
            <div className={styles.row}>
              <dt>Member since</dt>
              <dd className={styles.figure}>
                <time dateTime={user.created_at}>{formatDate(user.created_at)}</time>
              </dd>
            </div>
          </dl>
          <DeleteAccount />
        </section>
      </main>
    </>
  );
}
