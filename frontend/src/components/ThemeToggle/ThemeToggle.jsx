import { Moon, Sun } from "@phosphor-icons/react";
import { useState } from "react";

import { cx } from "@/lib/cx";
import styles from "./ThemeToggle.module.css";

const KEY = "skillbridge.theme";

/** The theme public/theme.js set before the app loaded (light when it didn't run). */
export function currentTheme() {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#161513" : "#FAF9F6");
  try {
    localStorage.setItem(KEY, theme); // a display preference only: nothing about the account
  } catch {
    // storage unavailable: the choice lasts until reload
  }
}

/**
 * Light / dark switch. A toggle button ("Dark theme", pressed when dark), so screen readers
 * hear the state; the icon shows what a click will switch to.
 */
export function ThemeToggle({ className }) {
  const [theme, setTheme] = useState(currentTheme);
  const dark = theme === "dark";
  const toggle = () => {
    const next = dark ? "light" : "dark";
    applyTheme(next);
    setTheme(next);
  };
  const Icon = dark ? Sun : Moon;
  return (
    <button
      type="button"
      className={cx(styles.toggle, className)}
      aria-pressed={dark}
      onClick={toggle}
      title={dark ? "Switch to light theme" : "Switch to dark theme"}
    >
      <Icon size={20} aria-hidden="true" />
      <span className="visually-hidden">Dark theme</span>
    </button>
  );
}
