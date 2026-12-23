import { useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router";

import { ApiError } from "@/api/client";
import { AccountCreatedError, END_REASON, useAuth } from "@/auth/AuthProvider";
import { PASSWORD_MIN_LENGTH, displayNameError, emailError, newPasswordError, validate } from "@/auth/validation";
import { AuthLayout, AuthPanel } from "@/components/AuthLayout/AuthLayout";
import { Banner } from "@/components/Banner/Banner";
import { Button } from "@/components/Button/Button";
import { FormField, PasswordField } from "@/components/FormField/FormField";
import { useDocumentTitle } from "@/lib/useDocumentTitle";
import styles from "@/pages/authForm.module.css";

const CHECKS = { displayName: displayNameError, email: emailError, password: newPasswordError };
const ORDER = ["displayName", "email", "password"];

export default function RegisterPage() {
  useDocumentTitle("Create your account");
  const { register } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [values, setValues] = useState({ displayName: "", email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [emailTaken, setEmailTaken] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const inFlight = useRef(false);
  const attempted = useRef(false);
  const fields = { displayName: useRef(null), email: useRef(null), password: useRef(null) };

  const update = (field) => (event) => {
    const next = { ...values, [field]: event.target.value };
    setValues(next);
    if (field === "email") setEmailTaken(false);
    if (attempted.current) setErrors(validate(next, CHECKS));
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    if (inFlight.current) return;
    attempted.current = true;
    const found = validate(values, CHECKS);
    setErrors(found);
    const first = ORDER.find((field) => found[field]);
    if (first) {
      fields[first].current?.focus();
      return;
    }

    inFlight.current = true;
    setSubmitting(true);
    setFormError(null);
    setEmailTaken(false);
    const email = values.email.trim();
    try {
      // Creates the account, then signs in; PublicOnlyRoute then redirects.
      await register({ email, password: values.password, displayName: values.displayName.trim() });
    } catch (error) {
      if (error instanceof AccountCreatedError) {
        navigate("/sign-in", { replace: true, state: { reason: END_REASON.REGISTERED, email, from: location.state?.from } });
        return;
      }
      if (error instanceof ApiError && error.status === 409) {
        setErrors({ email: error.message });
        setEmailTaken(true);
        fields.email.current?.focus();
      } else {
        const fieldErrors = error instanceof ApiError ? error.fieldErrors : {};
        setErrors({ displayName: fieldErrors.display_name, email: fieldErrors.email, password: fieldErrors.password });
        setFormError(error?.message ?? "We couldn't create your account. Please try again.");
      }
      inFlight.current = false;
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout>
      <AuthPanel
        title="Create your account"
        intro="After this, you’ll upload your resume and check what we read from it."
        footer={
          <>
            Already have an account?{" "}
            <Link to="/sign-in" state={{ from: location.state?.from }}>
              Sign in
            </Link>
          </>
        }
      >
        <form className={styles.form} onSubmit={onSubmit} noValidate>
          {formError && <Banner tone="danger">{formError}</Banner>}
          {emailTaken && (
            <Banner tone="info">
              This email already has an account.{" "}
              <Link to="/sign-in" state={{ email: values.email.trim(), from: location.state?.from }}>
                Sign in instead
              </Link>
            </Banner>
          )}
          <FormField
            id="displayName"
            ref={fields.displayName}
            label="Name"
            help="Shown on your account. A first name is fine."
            autoComplete="name"
            maxLength={100}
            value={values.displayName}
            onChange={update("displayName")}
            error={errors.displayName}
          />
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
            help={`At least ${PASSWORD_MIN_LENGTH} characters. A short phrase is easiest to remember, and spaces are allowed.`}
            autoComplete="new-password"
            value={values.password}
            onChange={update("password")}
            error={errors.password}
          />
          <Button type="submit" loading={submitting} loadingLabel="Creating your account…" className={styles.submit}>
            Create account
          </Button>
        </form>
      </AuthPanel>
    </AuthLayout>
  );
}
