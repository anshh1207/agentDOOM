import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BadgeCheck,
  Building2,
  ClipboardList,
  Flag,
  LogOut,
  Shield,
  Sparkles,
  UserCheck,
  UserX,
  Users,
} from "lucide-react";
import { api, buildMediaUrl } from "../api/client";
import { BadgePill } from "../components/BadgePill";
import { useAuth } from "../context/AuthContext";

export function AdminPortalPage() {
  const { user, isAuthenticated, applyAuthResponse, signOut } = useAuth();

  // Hidden Admin Login Form State
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loggingIn, setLoggingIn] = useState(false);

  // Admin Console Data
  const [analytics, setAnalytics] = useState(null);
  const [companyFilter, setCompanyFilter] = useState("flagged");
  const [companies, setCompanies] = useState([]);
  const [reports, setReports] = useState([]);
  const [usersList, setUsersList] = useState([]);
  const [aiPreviewMap, setAiPreviewMap] = useState({});
  const [banner, setBanner] = useState("");

  const isAdmin = isAuthenticated && user?.role === "Admin";

  const loadDashboardData = useCallback(async () => {
    if (!isAdmin) return;
    try {
      const [stats, compRows, reportRows, userRows] = await Promise.all([
        api.adminAnalytics(),
        companyFilter === "flagged"
          ? api.adminListFlaggedCompanies()
          : api.adminListCompanies(),
        api.adminListReports(),
        api.adminListUsers(),
      ]);
      setAnalytics(stats);
      setCompanies(compRows || []);
      setReports(reportRows || []);
      setUsersList(userRows || []);
    } catch (err) {
      setBanner(err.message);
    }
  }, [isAdmin, companyFilter]);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const handleAdminLogin = async (e) => {
    e.preventDefault();
    setLoggingIn(true);
    setLoginError("");
    try {
      const res = await api.adminLogin({ email, password });
      applyAuthResponse(res);
    } catch (err) {
      setLoginError(err.message);
    } finally {
      setLoggingIn(false);
    }
  };

  const handleAiPrescreen = async (companyId, documentId) => {
    setBanner("");
    try {
      const res = await api.adminAiPrescreenDocument(companyId, documentId);
      setAiPreviewMap((prev) => ({ ...prev, [documentId]: res.ai_analysis }));
      setBanner("AI Document pre-screening completed.");
      await loadDashboardData();
    } catch (err) {
      setBanner(err.message);
    }
  };

  const handleVerifyCompany = async (companyId, verificationStatus, badgeType) => {
    setBanner("");
    try {
      await api.adminVerifyCompany(companyId, {
        verification_status: verificationStatus,
        badge_type: badgeType,
      });
      setBanner(`Updated company #${companyId} → ${verificationStatus} (${badgeType}).`);
      await loadDashboardData();
    } catch (err) {
      setBanner(err.message);
    }
  };

  const handleReportAction = async (reportId, status, suspendUser) => {
    setBanner("");
    try {
      await api.adminHandleReport(reportId, {
        status,
        suspend_reported_user: suspendUser,
      });
      setBanner(
        suspendUser
          ? `Report #${reportId} resolved and account suspended.`
          : `Report #${reportId} marked ${status}.`
      );
      await loadDashboardData();
    } catch (err) {
      setBanner(err.message);
    }
  };

  const handleUserStatusToggle = async (targetUser) => {
    const nextStatus =
      targetUser.account_status === "Active" ? "Suspended" : "Active";
    try {
      await api.adminUpdateUserStatus(targetUser.user_id, nextStatus);
      setBanner(`User #${targetUser.user_id} set to ${nextStatus}.`);
      await loadDashboardData();
    } catch (err) {
      setBanner(err.message);
    }
  };

  // Hidden Admin Gate
  if (!isAdmin) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-black via-neutral-950 to-pink-950/50 px-4">
        <form
          onSubmit={handleAdminLogin}
          className="w-full max-w-md space-y-5 rounded-2xl border border-pink-500/30 bg-zinc-900/95 p-7 text-white shadow-2xl backdrop-blur"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-pink-600 to-rose-500">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold">
                Internal Admin Portal
              </h1>
              <p className="text-xs text-zinc-400">
                Restricted Website Management Console
              </p>
            </div>
          </div>

          {isAuthenticated && user?.role !== "Admin" && (
            <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
              Signed in as {user?.role}. Admin credentials are required for this portal.
            </div>
          )}

          {loginError && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
              {loginError}
            </div>
          )}

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-semibold text-zinc-300">
                Admin Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-zinc-300">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loggingIn}
            className="w-full rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 py-2.5 text-sm font-bold text-white hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
          >
            {loggingIn ? "Authenticating..." : "Sign In to Admin Console"}
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-neutral-950 text-zinc-100">
      <header className="border-b border-zinc-800 bg-gradient-to-r from-black via-zinc-950 to-pink-950/60 text-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <Shield className="h-6 w-6 text-pink-400" />
            <div>
              <h1 className="text-base font-bold">
                agentDOOM Private Admin Console
              </h1>
              <p className="text-xs text-zinc-400">
                {user?.email} · Hidden Internal Portal
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={signOut}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-semibold text-zinc-200 hover:border-pink-500/40 hover:text-pink-300"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {banner && (
          <div className="flex items-center justify-between rounded-xl border border-pink-500/30 bg-pink-500/15 px-4 py-3 text-xs font-semibold text-pink-200">
            <span>{banner}</span>
            <button type="button" onClick={() => setBanner("")}>
              ×
            </button>
          </div>
        )}

        {/* 9 LIVE ANALYTICS METRICS & CONTROLS (FR-44 to FR-46) */}
        {analytics && (
          <section className="space-y-3">
            <h2 className="text-sm font-bold uppercase tracking-wide text-pink-400">
              Live Platform Metrics (9 Controls)
            </h2>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {/* 1. Total Employees */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  1. Total Employees <Users className="h-4 w-4 text-pink-400" />
                </p>
                <p className="mt-2 text-2xl font-extrabold text-white">
                  {analytics.total_employees}
                </p>
              </div>

              {/* 2. Total Companies */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  2. Total Companies <Building2 className="h-4 w-4 text-sky-400" />
                </p>
                <p className="mt-2 text-2xl font-extrabold text-white">
                  {analytics.total_companies}
                </p>
              </div>

              {/* 3. Total Job Postings */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="text-xs font-semibold text-zinc-400">
                  3. Total Job Postings
                </p>
                <p className="mt-2 text-2xl font-extrabold text-white">
                  {analytics.total_job_postings}
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Open: {analytics.open_job_postings} · Closed:{" "}
                  {analytics.closed_job_postings}
                </p>
              </div>

              {/* 4. Total Applications */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  4. Total Applications{" "}
                  <ClipboardList className="h-4 w-4 text-emerald-400" />
                </p>
                <p className="mt-2 text-2xl font-extrabold text-white">
                  {analytics.total_applications}
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Withdrawn: {analytics.withdrawn_applications}
                </p>
              </div>

              {/* 5. Pending Company Verifications */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  5. Pending Company Verifications{" "}
                  <BadgeCheck className="h-4 w-4 text-amber-400" />
                </p>
                <p className="mt-2 text-2xl font-extrabold text-amber-400">
                  {analytics.pending_company_verifications}
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Flagged docs (&lt;18m):{" "}
                  {analytics.moderation_controls.flagged_companies_count}
                </p>
              </div>

              {/* 6. Reported Accounts */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  6. Reported Accounts <Flag className="h-4 w-4 text-rose-400" />
                </p>
                <p className="mt-2 text-2xl font-extrabold text-rose-400">
                  {analytics.reported_accounts.open_reports} Open
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Total Reports: {analytics.reported_accounts.total_reports} · Distinct Users:{" "}
                  {analytics.reported_accounts.distinct_reported_users}
                </p>
              </div>

              {/* 7. Active vs Inactive Users */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  7. Active vs. Inactive Users{" "}
                  <UserCheck className="h-4 w-4 text-emerald-400" />
                </p>
                <p className="mt-2 text-sm font-bold text-white">
                  Active: {analytics.active_vs_inactive_users.active} · Inactive:{" "}
                  {analytics.active_vs_inactive_users.inactive} · Suspended:{" "}
                  {analytics.active_vs_inactive_users.suspended}
                </p>
              </div>

              {/* 8. Activity Stats */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  8. Activity Stats <Activity className="h-4 w-4 text-pink-400" />
                </p>
                <p className="mt-2 text-xs font-semibold text-zinc-200">
                  Active Today: {analytics.activity_stats.active_today} · Avg Streak:{" "}
                  {analytics.activity_stats.average_activity_streak}d (Max{" "}
                  {analytics.activity_stats.max_activity_streak}d)
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Posts: {analytics.activity_stats.total_posts} · Messages:{" "}
                  {analytics.activity_stats.total_messages} · Challenges:{" "}
                  {analytics.activity_stats.completed_daily_challenges}
                </p>
              </div>

              {/* 9. Moderation Controls */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <p className="flex items-center justify-between text-xs font-semibold text-zinc-400">
                  9. Moderation & Suspension Controls{" "}
                  <UserX className="h-4 w-4 text-pink-400" />
                </p>
                <p className="mt-2 text-xs font-semibold text-zinc-200">
                  Open Reports: {analytics.moderation_controls.open_reports_count} ·
                  Suspended: {analytics.moderation_controls.suspended_accounts_count}
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Use queues below to resolve reports, suspend accounts, or assign badges.
                </p>
              </div>
            </div>
          </section>
        )}

        {/* COMPANY VERIFICATION & DOCUMENT AI-REVIEW QUEUE */}
        <section className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-bold text-white">
                Company Verification & Document AI-Review Queue
              </h2>
              <p className="text-xs text-zinc-400">
                Run Gemini AI pre-screening and assign Blue Tick (established) or Yellow Tick (startup) badges.
              </p>
            </div>
            <div className="flex rounded-lg border border-zinc-800 bg-zinc-950 p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setCompanyFilter("flagged")}
                className={`rounded-md px-3 py-1.5 ${
                  companyFilter === "flagged"
                    ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white shadow-sm"
                    : "text-zinc-400"
                }`}
              >
                Flagged / Pending
              </button>
              <button
                type="button"
                onClick={() => setCompanyFilter("all")}
                className={`rounded-md px-3 py-1.5 ${
                  companyFilter === "all"
                    ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white shadow-sm"
                    : "text-zinc-400"
                }`}
              >
                All Companies
              </button>
            </div>
          </div>

          <div className="mt-4 space-y-4">
            {companies.length === 0 ? (
              <p className="py-6 text-center text-xs text-zinc-400">
                No companies in this queue.
              </p>
            ) : (
              companies.map((comp) => (
                <div
                  key={comp.company_id}
                  className="rounded-xl border border-zinc-800 bg-zinc-950/60 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-bold text-white">
                          {comp.company_name}
                        </h3>
                        <BadgePill
                          badgeType={comp.badge_type}
                          verificationStatus={comp.verification_status}
                        />
                        {comp.is_startup && (
                          <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[11px] font-semibold text-amber-300">
                            Startup
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-zinc-400">
                        {comp.industry} · {comp.company_size} · Reg:{" "}
                        {comp.quiz?.registration_info || "N/A"}
                      </p>
                    </div>

                    {/* Blue Tick / Yellow Tick / Reject Buttons */}
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          handleVerifyCompany(
                            comp.company_id,
                            "Approved",
                            "Blue_Tick"
                          )
                        }
                        className="rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-sky-500"
                      >
                        Approve Blue Tick
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          handleVerifyCompany(
                            comp.company_id,
                            "Approved",
                            "Yellow_Tick"
                          )
                        }
                        className="rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-semibold text-black hover:bg-amber-400"
                      >
                        Approve Yellow Tick
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          handleVerifyCompany(comp.company_id, "Rejected", "None")
                        }
                        className="rounded-lg border border-rose-500/30 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/15"
                      >
                        Reject
                      </button>
                    </div>
                  </div>

                  {/* Documents */}
                  <div className="mt-3 space-y-2">
                    {(comp.documents || []).map((doc) => {
                      const aiInfo = aiPreviewMap[doc.document_id];
                      return (
                        <div
                          key={doc.document_id}
                          className={`rounded-lg border p-3 text-xs ${
                            doc.flagged_for_admin_review
                              ? "border-amber-500/30 bg-amber-500/10"
                              : "border-zinc-800 bg-zinc-900"
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <span className="font-bold text-white">
                                {doc.document_type}
                              </span>
                              {doc.expiry_date && (
                                <span className="ml-2 text-zinc-400">
                                  Expires: {doc.expiry_date}
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2">
                              <a
                                href={buildMediaUrl(doc.file_url)}
                                target="_blank"
                                rel="noreferrer"
                                className="font-semibold text-pink-400 underline"
                              >
                                View File
                              </a>
                              <button
                                type="button"
                                onClick={() =>
                                  handleAiPrescreen(comp.company_id, doc.document_id)
                                }
                                className="inline-flex items-center gap-1 rounded bg-gradient-to-r from-pink-600 to-rose-500 px-2.5 py-1 text-[11px] font-semibold text-white hover:from-pink-500 hover:to-rose-400"
                              >
                                <Sparkles className="h-3 w-3 text-pink-100" />
                                AI Pre-Screen
                              </button>
                            </div>
                          </div>
                          {doc.ai_verification_notes && (
                            <p className="mt-1.5 text-[11px] text-zinc-300">
                              {doc.ai_verification_notes}
                            </p>
                          )}
                          {aiInfo && (
                            <p className="mt-1 text-[11px] font-semibold text-pink-300">
                              Gemini Recommendation: {aiInfo.recommended_badge} (Valid
                              18m: {String(aiInfo.is_valid_18_months)})
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        {/* REPORTED ACCOUNTS MODERATION & USER SUSPENSION */}
        <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm lg:col-span-6">
            <h2 className="text-base font-bold text-white">
              Reported Accounts Moderation ({reports.length})
            </h2>
            <div className="mt-4 space-y-3">
              {reports.length === 0 ? (
                <p className="text-xs text-zinc-400">No reports filed.</p>
              ) : (
                reports.map((rep) => (
                  <div
                    key={rep.report_id}
                    className="rounded-lg border border-zinc-800 bg-zinc-950 p-3.5 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">
                        Reported: {rep.reported_user_name} ({rep.reported_user_role})
                      </span>
                      <span className="rounded bg-zinc-800 px-2 py-0.5 text-[11px] font-semibold text-pink-300">
                        {rep.status}
                      </span>
                    </div>
                    <p className="mt-1 text-zinc-300">Reason: {rep.reason}</p>
                    <p className="mt-0.5 text-[11px] text-zinc-500">
                      Reporter: {rep.reporter_name}
                    </p>
                    {rep.status === "Open" && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() =>
                            handleReportAction(rep.report_id, "Resolved", true)
                          }
                          className="rounded bg-rose-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-rose-500"
                        >
                          Resolve & Suspend User
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            handleReportAction(rep.report_id, "Resolved", false)
                          }
                          className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
                        >
                          Resolve Only
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            handleReportAction(rep.report_id, "Dismissed", false)
                          }
                          className="rounded border border-zinc-700 px-2.5 py-1 text-[11px] font-semibold text-zinc-300"
                        >
                          Dismiss
                        </button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Account Status Controls */}
          <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm lg:col-span-6">
            <h2 className="text-base font-bold text-white">
              Account Suspension Controls ({usersList.length})
            </h2>
            <div className="mt-4 max-h-96 space-y-2 overflow-y-auto">
              {usersList
                .filter((u) => u.role !== "Admin")
                .map((u) => (
                  <div
                    key={u.user_id}
                    className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs"
                  >
                    <div>
                      <p className="font-bold text-white">
                        {u.name}{" "}
                        <span className="font-normal text-zinc-400">
                          ({u.role})
                        </span>
                      </p>
                      <p className="text-[11px] text-zinc-400">
                        {u.email} · Status: {u.account_status}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleUserStatusToggle(u)}
                      className={`rounded px-2.5 py-1 text-[11px] font-semibold ${
                        u.account_status === "Active"
                          ? "border border-rose-500/30 text-rose-300 hover:bg-rose-500/15"
                          : "bg-emerald-600 text-white hover:bg-emerald-500"
                      }`}
                    >
                      {u.account_status === "Active" ? "Suspend" : "Activate"}
                    </button>
                  </div>
                ))}
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
