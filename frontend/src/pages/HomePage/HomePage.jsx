import { useAuth } from "@/auth/AuthProvider";
import { AppHeader } from "@/components/AppHeader/AppHeader";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./HomePage.module.css";

const DATE = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : DATE.format(date);
}

/** Signed-in home. Resumes and matches are not connected yet; this confirms the account. */
export default function HomePage() {
  useDocumentTitle("Your account");
  const { user } = useAuth();
  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <h1 className={styles.title}>Welcome, {user.display_name}</h1>
        <p className={styles.lead}>
          Your account is ready. Uploading your resume and seeing your job matches will be available here soon.
        </p>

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
        </section>
      </main>
    </>
  );
}
