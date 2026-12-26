import { SignOut } from "@phosphor-icons/react";

import { NavLink, useNavigate } from "react-router";

import { END_REASON, useAuth } from "@/auth/AuthProvider";
import { Button } from "@/components/Button/Button";
import { ThemeToggle } from "@/components/ThemeToggle/ThemeToggle";
import { Wordmark } from "@/components/Wordmark/Wordmark";
import styles from "./AppHeader.module.css";

/** Top bar for signed-in pages: wordmark, the main sections, who is signed in, and Sign out. */
export function AppHeader() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  // Straight to sign-in, where the notice confirms it; "/" is the landing page afterwards.
  const leave = () => {
    signOut();
    navigate("/sign-in", { replace: true, state: { reason: END_REASON.SIGNED_OUT } });
  };
  return (
    <header className={styles.header}>
      <div className={styles.inner}>
        <Wordmark to="/" />
        <nav className={styles.nav} aria-label="Main">
          <NavLink to="/" end className={styles.navLink}>
            Dashboard
          </NavLink>
          <NavLink to="/matches" className={styles.navLink}>
            Matches
          </NavLink>
          <NavLink to="/jobs" className={styles.navLink}>
            Jobs
          </NavLink>
          <NavLink to="/history" className={styles.navLink}>
            History
          </NavLink>
        </nav>
        <div className={styles.account}>
          <p className={styles.who}>
            <span className="visually-hidden">Signed in as </span>
            <span className={styles.name}>{user?.display_name}</span>
            <span className={styles.email}>{user?.email}</span>
          </p>
          <ThemeToggle />
          <Button variant="secondary" icon={SignOut} onClick={leave} className={styles.signOut}>
            Sign out
          </Button>
        </div>
      </div>
    </header>
  );
}
