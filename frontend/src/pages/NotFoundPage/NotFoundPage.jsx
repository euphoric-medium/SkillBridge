import { Link } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { Wordmark } from "@/components/Wordmark/Wordmark";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "./NotFoundPage.module.css";

export default function NotFoundPage() {
  useDocumentTitle("Page not found");
  const { status } = useAuth();
  return (
    <main className={styles.page}>
      <Wordmark to="/" />
      <div className={styles.body}>
        <h1 className={styles.title}>Page not found</h1>
        <p className={styles.text}>This address doesn&rsquo;t match any page in SkillBridge.</p>
        <p className={styles.text}>
          <Link to="/">{status === "signedIn" ? "Go to your account" : "Go to sign in"}</Link>
        </p>
      </div>
    </main>
  );
}
