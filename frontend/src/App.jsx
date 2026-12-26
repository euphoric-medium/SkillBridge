import { BrowserRouter, Route, Routes } from "react-router";

import { AuthProvider } from "@/auth/AuthProvider";
import { ProtectedRoute, PublicOnlyRoute, RootRoute } from "@/auth/routes";
import { WakeNotice } from "@/components/WakeNotice/WakeNotice";
import HistoryPage from "@/pages/HistoryPage/HistoryPage";
import HistoryRunPage from "@/pages/HistoryRunPage/HistoryRunPage";
import HomePage from "@/pages/HomePage/HomePage";
import JobPage from "@/pages/JobPage/JobPage";
import JobsPage from "@/pages/JobsPage/JobsPage";
import LandingPage from "@/pages/LandingPage/LandingPage";
import MatchesPage from "@/pages/MatchesPage/MatchesPage";
import NotFoundPage from "@/pages/NotFoundPage/NotFoundPage";
import ProfilePage from "@/pages/ProfilePage/ProfilePage";
import RegisterPage from "@/pages/RegisterPage/RegisterPage";
import ResumePage from "@/pages/ResumePage/ResumePage";
import SignInPage from "@/pages/SignInPage/SignInPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<PublicOnlyRoute />}>
        <Route path="/sign-in" element={<SignInPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>
      <Route path="/" element={<RootRoute home={<HomePage />} landing={<LandingPage />} />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/resumes/:resumeId" element={<ResumePage />} />
        <Route path="/resumes/:resumeId/profile" element={<ProfilePage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/jobs/:jobId" element={<JobPage />} />
        <Route path="/matches" element={<MatchesPage />} />
        <Route path="/matches/:runId" element={<MatchesPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/history/:runId" element={<HistoryRunPage />} />
      </Route>
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
        <WakeNotice />
      </AuthProvider>
    </BrowserRouter>
  );
}
