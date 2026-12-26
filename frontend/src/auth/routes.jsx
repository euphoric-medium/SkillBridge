/** Route guards: ProtectedRoute for signed-in pages, PublicOnlyRoute for sign-in and register, RootRoute for "/". */

import { Navigate, Outlet, useLocation } from "react-router";

import { useAuth } from "@/auth/AuthProvider";
import { safeRedirect } from "@/auth/validation";
import { Button } from "@/components/Button/Button";
import { PageStatus } from "@/components/PageStatus/PageStatus";

function SessionCheck() {
  const auth = useAuth();
  if (auth.status === "restoring") return <PageStatus loading title="Checking your session…" />;
  return (
    <PageStatus
      title="We couldn't check your session"
      message={auth.error}
      action={<Button onClick={auth.retry}>Try again</Button>}
    />
  );
}

export function ProtectedRoute() {
  const auth = useAuth();
  const location = useLocation();
  if (auth.status === "restoring" || auth.status === "unavailable") return <SessionCheck />;
  if (auth.status !== "signedIn") {
    const from = `${location.pathname}${location.search}`;
    return <Navigate to="/sign-in" replace state={{ from, reason: auth.endReason }} />;
  }
  return <Outlet />;
}

export function PublicOnlyRoute() {
  const auth = useAuth();
  const location = useLocation();
  if (auth.status === "restoring" || auth.status === "unavailable") return <SessionCheck />;
  if (auth.status === "signedIn") return <Navigate to={safeRedirect(location.state?.from)} replace />;
  return <Outlet />;
}

/**
 * "/": the home page when signed in, the public landing page for a new visitor. Someone whose
 * session just ended (expired or signed out) goes to sign-in instead, where the notice explains why.
 */
export function RootRoute({ home, landing }) {
  const auth = useAuth();
  if (auth.status === "restoring" || auth.status === "unavailable") return <SessionCheck />;
  if (auth.status === "signedIn") return home;
  if (auth.endReason) return <Navigate to="/sign-in" replace state={{ from: "/", reason: auth.endReason }} />;
  return landing;
}
