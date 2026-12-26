import { useRef, useState } from "react";
import { Link, useLocation } from "react-router";

import { ApiError } from "@/api/client";
import { END_REASON, useAuth } from "@/auth/AuthProvider";
import { emailError, passwordPresentError, validate } from "@/auth/validation";
import { AuthLayout, AuthPanel } from "@/components/AuthLayout/AuthLayout";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { FormField, PasswordField } from "@/components/FormField/FormField";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "@/pages/authForm.module.css";

const CHECKS = { email: emailError, password: passwordPresentError };

const NOTICES = {
  [END_REASON.EXPIRED]: ["warning", "Your session has ended. Sign in again to continue."],
  [END_REASON.SIGNED_OUT]: ["success", "You've signed out."],
  [END_REASON.REGISTERED]: ["success", "Your account was created. Sign in to continue."],
  [END_REASON.DELETED]: ["success", "Your account and everything in it have been deleted."],
};

export default function SignInPage() {
  useDocumentTitle("Sign in");
  const { signIn, endReason } = useAuth();
  const location = useLocation();
  // The redirect's reason first; otherwise a session that ended on this page itself
  // (a stored token found here and rejected, or already expired).
  const notice = NOTICES[location.state?.reason ?? endReason];

  const [values, setValues] = useState({ email: location.state?.email ?? "", password: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const inFlight = useRef(false); // blocks a second submit before React re-renders
  const attempted = useRef(false);
  const fields = { email: useRef(null), password: useRef(null) };

  const update = (field) => (event) => {
    const next = { ...values, [field]: event.target.value };
    setValues(next);
    if (attempted.current) setErrors(validate(next, CHECKS)); // live re-check after the first try
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    if (inFlight.current) return;
    attempted.current = true;
    const found = validate(values, CHECKS);
    setErrors(found);
    const first = Object.keys(CHECKS).find((field) => found[field]);
    if (first) {
      fields[first].current?.focus();
      return;
    }

    inFlight.current = true;
    setSubmitting(true);
    setFormError(null);
    try {
      // On success the auth state changes and PublicOnlyRoute redirects.
      await signIn({ email: values.email.trim(), password: values.password });
    } catch (error) {
      const fieldErrors = error instanceof ApiError ? error.fieldErrors : {};
      setErrors({ email: fieldErrors.username ?? fieldErrors.email, password: fieldErrors.password });
      setFormError(error?.message ?? "Sign-in failed. Please try again.");
      inFlight.current = false;
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <AuthPanel
        title="Sign in"
        footer={
          <>
            New to SkillBridge?{" "}
            <Link to="/register" state={{ from: location.state?.from }}>
              Create an account
            </Link>
          </>
        }
      >
        <form className={styles.form} onSubmit={onSubmit} noValidate>
          {notice && !formError && <Banner tone={notice[0]}>{notice[1]}</Banner>}
          {formError && <Banner tone="danger">{formError}</Banner>}
          <FormField
            id="email"
            ref={fields.email}
            label="Email"
            type="email"
            autoComplete="email"
            inputMode="email"
            autoCapitalize="none"
            spellCheck={false}
            value={values.email}
            onChange={update("email")}
            error={errors.email}
          />
          <PasswordField
            id="password"
            ref={fields.password}
            label="Password"
            autoComplete="current-password"
            value={values.password}
            onChange={update("password")}
            error={errors.password}
          />
          <Button type="submit" loading={submitting} loadingLabel="Signing in…" className={styles.submit}>
            Sign in
          </Button>
        </form>
      </AuthPanel>
    </AuthLayout>
  );
}
