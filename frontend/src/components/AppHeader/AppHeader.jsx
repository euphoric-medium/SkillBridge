import { SignOut } from "@phosphor-icons/react";

import { useAuth } from "@/auth/AuthProvider";
import { Button } from "@/components/Button/Button";
import { Wordmark } from "@/components/Wordmark/Wordmark";
import styles from "./AppHeader.module.css";

/** Top bar for signed-in pages: wordmark, who is signed in, and Sign out. */
export function AppHeader() {
  const { user, signOut } = useAuth();
  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <Wordmark to="/" />
        <div className={styles.account}>
          <p className={styles.who}>
            <span className="visually-hidden">Signed in as </span>
            <span className={styles.name}>{user?.display_name}</span>
            <span className={styles.email}>{user?.email}</span>
          </p>
          <Button variant="secondary" icon={SignOut} onClick={signOut} className={styles.signOut}>
            Sign out
          </Button>
        </div>
      </div>
    </header>
  );
}
