import { useCallback, useEffect, useState } from "react";
import {
  Bookmark,
  Briefcase,
  CheckCircle2,
  ClipboardList,
  Flame,
  MessageSquare,
  Search,
  Sparkles,
  TrendingUp,
  Upload,
  User,
  UserCheck,
  UserPlus,
  Users,
} from "lucide-react";
import { api, buildMediaUrl } from "../api/client";
import { BadgePill } from "../components/BadgePill";
import { FeedPostsSection } from "../components/FeedPostsSection";
import { MessagingPanel } from "../components/MessagingPanel";
import { Navbar } from "../components/Navbar";
import { StatusStepper } from "../components/StatusStepper";
import { useAuth } from "../context/AuthContext";

const TABS = [
  { id: "feed", label: "Job Feed", icon: Briefcase },
  { id: "applications", label: "Applications", icon: ClipboardList },
  { id: "posts", label: "Community", icon: Sparkles },
  { id: "saved", label: "Saved", icon: Bookmark },
  { id: "network", label: "Network", icon: Users },
  { id: "messages", label: "Inbox", icon: MessageSquare },
  { id: "profile", label: "Profile & Resume", icon: User },
];

export function EmployeeWorkspace() {
  const { user, employeeProfile, refreshMe, signOut } = useAuth();
  const [activeTab, setActiveTab] = useState("feed");

  // Navbar counters & notifications
  const [unreadMessages, setUnreadMessages] = useState(0);
  const [notifications, setNotifications] = useState([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  // Job Feed & Smart Filters
  const [filterQ, setFilterQ] = useState("");
  const [filterLocation, setFilterLocation] = useState("");
  const [filterSalaryMin, setFilterSalaryMin] = useState("");
  const [filterJobType, setFilterJobType] = useState("");
  const [aiOnlyMode, setAiOnlyMode] = useState(true);

  const [recommendations, setRecommendations] = useState([]);
  const [filteredJobs, setFilteredJobs] = useState([]);
  const [trendingJobs, setTrendingJobs] = useState([]);
  const [savedJobs, setSavedJobs] = useState([]);
  const [loadingJobs, setLoadingJobs] = useState(false);

  // Applications
  const [applications, setApplications] = useState([]);

  // Posts & Saved Posts
  const [posts, setPosts] = useState([]);
  const [savedPosts, setSavedPosts] = useState([]);

  // Daily Skill Challenge & Skill Improvement
  const [challenge, setChallenge] = useState(null);
  const [selectedOption, setSelectedOption] = useState("");
  const [challengeResult, setChallengeResult] = useState(null);
  const [skillImprovement, setSkillImprovement] = useState({
    total_matches_analyzed: 0,
    missing_skills: [],
  });

  // Networking
  const [connections, setConnections] = useState([]);
  const [pendingIncoming, setPendingIncoming] = useState([]);
  const [pendingOutgoing, setPendingOutgoing] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [netStats, setNetStats] = useState(null);

  // Profile editing & Resume upload
  const [profName, setProfName] = useState(user?.name || "");
  const [profHeadline, setProfHeadline] = useState(employeeProfile?.headline || "");
  const [profLocation, setProfLocation] = useState(employeeProfile?.location || "");
  const [profSkills, setProfSkills] = useState(
    (employeeProfile?.skills || []).join(", ")
  );
  const [profEducation, setProfEducation] = useState(
    (employeeProfile?.education || [])
      .map((e) => (typeof e === "string" ? e : JSON.stringify(e)))
      .join("\n")
  );
  const [profExperience, setProfExperience] = useState(
    (employeeProfile?.experience || [])
      .map((e) => (typeof e === "string" ? e : JSON.stringify(e)))
      .join("\n")
  );
  const [uploadingResume, setUploadingResume] = useState(false);

  const [banner, setBanner] = useState({ type: "", text: "" });

  const showNotice = (text, type = "info") => {
    setBanner({ type, text });
  };

  useEffect(() => {
    setProfName(user?.name || "");
    setProfHeadline(employeeProfile?.headline || "");
    setProfLocation(employeeProfile?.location || "");
    setProfSkills((employeeProfile?.skills || []).join(", "));
    setProfEducation(
      (employeeProfile?.education || [])
        .map((e) => (typeof e === "string" ? e : JSON.stringify(e)))
        .join("\n")
    );
    setProfExperience(
      (employeeProfile?.experience || [])
        .map((e) => (typeof e === "string" ? e : JSON.stringify(e)))
        .join("\n")
    );
  }, [user, employeeProfile]);

  const loadNotificationsAndUnread = useCallback(async () => {
    try {
      const [msgCount, notifData] = await Promise.all([
        api.getUnreadMessageCount(),
        api.listNotifications(),
      ]);
      setUnreadMessages(msgCount?.unread_count ?? 0);
      setUnreadNotifications(notifData?.unread_count ?? 0);
      setNotifications(notifData?.notifications || []);
    } catch (_err) {
      // ignore transient errors
    }
  }, []);

  const loadJobsAndRecommendations = useCallback(async () => {
    setLoadingJobs(true);
    try {
      const params = {
        location: filterLocation || undefined,
        salary_min: filterSalaryMin || undefined,
        job_type: filterJobType || undefined,
      };
      const [recs, jobsList, trending, saved, skillImp] = await Promise.all([
        api.getJobRecommendations(params),
        api.searchJobs({ ...params, q: filterQ || undefined }),
        api.getTrendingJobs(6),
        api.getSavedJobs(),
        api.getSkillImprovement(),
      ]);
      setRecommendations(recs || []);
      setFilteredJobs(jobsList || []);
      setTrendingJobs(trending || []);
      setSavedJobs(saved || []);
      setSkillImprovement(
        skillImp || { total_matches_analyzed: 0, missing_skills: [] }
      );
    } catch (err) {
      showNotice(err.message, "error");
    } finally {
      setLoadingJobs(false);
    }
  }, [filterQ, filterLocation, filterSalaryMin, filterJobType]);

  const loadApplications = useCallback(async () => {
    try {
      const rows = await api.getMyApplications();
      setApplications(rows || []);
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, []);

  const loadPosts = useCallback(async () => {
    try {
      const [allPosts, saved] = await Promise.all([
        api.listPosts(),
        api.listSavedPosts(),
      ]);
      setPosts(allPosts || []);
      setSavedPosts(saved || []);
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, []);

  const loadDailyChallenge = useCallback(async () => {
    try {
      const ch = await api.getDailyChallenge();
      setChallenge(ch);
      setSelectedOption("");
      setChallengeResult(null);
    } catch (_err) {
      // ignore
    }
  }, []);

  const loadNetworking = useCallback(async () => {
    try {
      const [accepted, incoming, outgoing, sugg, stats] = await Promise.all([
        api.listConnections({ status: "Accepted" }),
        api.listConnections({ status: "Pending", direction: "incoming" }),
        api.listConnections({ status: "Pending", direction: "outgoing" }),
        api.getConnectionSuggestions(20),
        api.getNetworkingStats(),
      ]);
      setConnections(accepted || []);
      setPendingIncoming(incoming || []);
      setPendingOutgoing(outgoing || []);
      setSuggestions(sugg || []);
      setNetStats(stats);
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, []);

  useEffect(() => {
    loadNotificationsAndUnread();
    loadJobsAndRecommendations();
    loadApplications();
    loadPosts();
    loadDailyChallenge();
    loadNetworking();
  }, [
    loadNotificationsAndUnread,
    loadJobsAndRecommendations,
    loadApplications,
    loadPosts,
    loadDailyChallenge,
    loadNetworking,
  ]);

  const savedJobIds = new Set(savedJobs.map((j) => j.job_id));
  const appliedJobIds = new Set(applications.map((a) => a.job_id));

  const handleApply = async (jobId) => {
    try {
      await api.applyToJob({ job_id: jobId });
      showNotice("Application submitted successfully!", "success");
      await Promise.all([loadApplications(), loadNotificationsAndUnread()]);
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleToggleSaveJob = async (jobId) => {
    try {
      if (savedJobIds.has(jobId)) {
        await api.unsaveJob(jobId);
      } else {
        await api.saveJob(jobId);
      }
      const saved = await api.getSavedJobs();
      setSavedJobs(saved || []);
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleWithdraw = async (applicationId) => {
    try {
      await api.withdrawApplication(applicationId);
      showNotice("Application withdrawn.", "info");
      await loadApplications();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleChallengeSubmit = async (e) => {
    e.preventDefault();
    if (!challenge || !selectedOption) return;
    try {
      const res = await api.submitDailyChallenge(
        challenge.challenge_id,
        selectedOption
      );
      setChallengeResult(res);
      await refreshMe();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleNewChallenge = async () => {
    try {
      const ch = await api.generateDailyChallenge();
      setChallenge(ch);
      setSelectedOption("");
      setChallengeResult(null);
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleConnect = async (receiverId, connectionType = "Connect") => {
    try {
      await api.sendConnectionOrFollow({
        receiver_id: receiverId,
        connection_type: connectionType,
      });
      showNotice(
        connectionType === "Follow"
          ? "Now following company!"
          : "Connection request sent!",
        "success"
      );
      await loadNetworking();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleRespondConnection = async (connectionId, status) => {
    try {
      await api.respondConnection(connectionId, status);
      await loadNetworking();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleResumeUpload = async (file) => {
    if (!file) return;
    setUploadingResume(true);
    try {
      await api.uploadAndParseResume(file, false);
      await refreshMe();
      await loadJobsAndRecommendations();
      showNotice(
        "Resume uploaded! Gemini AI auto-filled your profile and updated your completion score.",
        "success"
      );
    } catch (err) {
      showNotice(err.message, "error");
    } finally {
      setUploadingResume(false);
    }
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    try {
      await api.updateMyEmployeeProfile({
        name: profName.trim() || undefined,
        headline: profHeadline.trim() || null,
        location: profLocation.trim() || null,
        skills: profSkills
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        education: profEducation
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
        experience: profExperience
          .split("\n")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      await refreshMe();
      showNotice("Profile updated and score recalculated.", "success");
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleMarkNotificationRead = async (id) => {
    await api.markNotificationRead(id);
    await loadNotificationsAndUnread();
  };

  const handleMarkAllNotificationsRead = async () => {
    await api.markAllNotificationsRead();
    await loadNotificationsAndUnread();
  };

  const tabsWithBadges = TABS.map((t) =>
    t.id === "messages"
      ? { ...t, badge: unreadMessages }
      : t.id === "applications"
      ? { ...t, badge: applications.filter((a) => !a.is_withdrawn).length }
      : t
  );

  const displayedJobs = aiOnlyMode
    ? recommendations.map((r) => ({ ...r.job, _ai: r }))
    : filteredJobs.map((j) => ({ ...j, _ai: null }));

  return (
    <div className="min-h-screen bg-neutral-950 text-zinc-100">
      <Navbar
        user={user}
        employeeProfile={employeeProfile}
        tabs={tabsWithBadges}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        unreadMessages={unreadMessages}
        unreadNotifications={unreadNotifications}
        notifications={notifications}
        onMarkNotificationRead={handleMarkNotificationRead}
        onMarkAllNotificationsRead={handleMarkAllNotificationsRead}
        onSignOut={signOut}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {banner.text && (
          <div
            className={`mb-4 flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-medium ${
              banner.type === "error"
                ? "border-rose-500/30 bg-rose-500/15 text-rose-300"
                : banner.type === "success"
                ? "border-emerald-500/30 bg-emerald-500/15 text-emerald-300"
                : "border-pink-500/30 bg-pink-500/15 text-pink-200"
            }`}
          >
            <span>{banner.text}</span>
            <button
              type="button"
              onClick={() => setBanner({ type: "", text: "" })}
              className="ml-4 font-bold opacity-70 hover:opacity-100"
            >
              ×
            </button>
          </div>
        )}

        {/* TAB 1: JOB FEED, SMART FILTERS, TRENDING, DAILY CHALLENGE */}
        {activeTab === "feed" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-8">
              {/* Smart Filters Bar */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-sm font-bold text-white">
                    Daily Job Feed & Smart Filters
                  </h2>
                  <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-pink-300">
                    <input
                      type="checkbox"
                      checked={aiOnlyMode}
                      onChange={(e) => setAiOnlyMode(e.target.checked)}
                      className="h-4 w-4 rounded border-zinc-700 bg-zinc-950 text-pink-500 accent-pink-500"
                    />
                    AI Match Ranking
                  </label>
                </div>

                <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-12">
                  {!aiOnlyMode && (
                    <div className="relative sm:col-span-3">
                      <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-pink-400" />
                      <input
                        type="text"
                        value={filterQ}
                        onChange={(e) => setFilterQ(e.target.value)}
                        placeholder="Keyword..."
                        className="w-full rounded-lg border border-zinc-800 bg-zinc-950 py-1.5 pl-8 pr-2 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                  )}
                  <input
                    type="text"
                    value={filterLocation}
                    onChange={(e) => setFilterLocation(e.target.value)}
                    placeholder="Location (e.g. Bengaluru)"
                    className={`rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none ${
                      aiOnlyMode ? "sm:col-span-4" : "sm:col-span-3"
                    }`}
                  />
                  <input
                    type="number"
                    min="0"
                    value={filterSalaryMin}
                    onChange={(e) => setFilterSalaryMin(e.target.value)}
                    placeholder="Min Salary"
                    className={`rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none ${
                      aiOnlyMode ? "sm:col-span-3" : "sm:col-span-2"
                    }`}
                  />
                  <select
                    value={filterJobType}
                    onChange={(e) => setFilterJobType(e.target.value)}
                    className={`rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-1.5 text-xs text-white focus:border-pink-500 focus:outline-none ${
                      aiOnlyMode ? "sm:col-span-3" : "sm:col-span-2"
                    }`}
                  >
                    <option value="">All Job Types</option>
                    <option value="Full-Time">Full-Time</option>
                    <option value="Part-Time">Part-Time</option>
                    <option value="Internship">Internship</option>
                  </select>
                  <button
                    type="button"
                    onClick={loadJobsAndRecommendations}
                    className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3 py-1.5 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400 sm:col-span-2"
                  >
                    Apply Filters
                  </button>
                </div>
              </div>

              {/* Job Cards */}
              {loadingJobs ? (
                <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
                  Loading personalized job feed...
                </div>
              ) : displayedJobs.length === 0 ? (
                <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
                  No open jobs match your current filters.
                </div>
              ) : (
                <div className="space-y-3">
                  {displayedJobs.map((job) => {
                    const isSaved = savedJobIds.has(job.job_id);
                    const hasApplied = appliedJobIds.has(job.job_id);
                    return (
                      <div
                        key={job.job_id}
                        className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm hover:border-pink-500/30"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <div className="flex flex-wrap items-center gap-2">
                              <h3 className="text-base font-bold text-white">
                                {job.title}
                              </h3>
                              {job._ai && (
                                <span className="inline-flex items-center gap-1 rounded-full bg-pink-500/15 px-2.5 py-0.5 text-xs font-bold text-pink-300 ring-1 ring-pink-500/30">
                                  <Sparkles className="h-3 w-3" />
                                  {Math.round(job._ai.match_score)}% AI Match
                                </span>
                              )}
                            </div>
                            <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-zinc-400">
                              <span className="font-semibold text-zinc-200">
                                {job.company?.company_name || "Employer"}
                              </span>
                              {job.company?.badge_type &&
                                job.company.badge_type !== "None" && (
                                  <BadgePill badgeType={job.company.badge_type} />
                                )}
                              <span>· {job.job_type}</span>
                              {job.location && <span>· {job.location}</span>}
                              {(job.salary_min || job.salary_max) && (
                                <span className="font-semibold text-emerald-400">
                                  · {job.salary_min ?? 0} – {job.salary_max ?? "Open"}
                                </span>
                              )}
                            </div>
                          </div>

                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              onClick={() => handleToggleSaveJob(job.job_id)}
                              className={`inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                                isSaved
                                  ? "border-pink-500/40 bg-pink-500/15 text-pink-300"
                                  : "border-zinc-700 text-zinc-300 hover:border-pink-500/40"
                              }`}
                            >
                              <Bookmark className="h-3.5 w-3.5" />
                              {isSaved ? "Saved" : "Save"}
                            </button>

                            <button
                              type="button"
                              disabled={hasApplied}
                              onClick={() => handleApply(job.job_id)}
                              className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-4 py-1.5 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400 disabled:from-emerald-600 disabled:to-emerald-600 disabled:opacity-90"
                            >
                              {hasApplied ? "Applied" : "Quick Apply"}
                            </button>
                          </div>
                        </div>

                        <p className="mt-3 text-xs leading-relaxed text-zinc-300">
                          {job.description}
                        </p>

                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {(job.required_skills || []).map((skill) => (
                            <span
                              key={skill}
                              className="rounded-full bg-zinc-800 px-2.5 py-0.5 text-[11px] font-medium text-zinc-200"
                            >
                              {skill}
                            </span>
                          ))}
                        </div>

                        {job._ai && (
                          <div className="mt-3 rounded-lg border border-pink-500/30 bg-pink-950/20 p-3 text-xs">
                            <p className="text-zinc-200">
                              <span className="font-semibold text-pink-400">
                                AI Insight:{" "}
                              </span>
                              {job._ai.match_explanation}
                            </p>
                            {job._ai.missing_skills?.length > 0 && (
                              <p className="mt-1 text-[11px] text-amber-300">
                                <span className="font-semibold">
                                  Missing Skills:{" "}
                                </span>
                                {job._ai.missing_skills.join(", ")}
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Right Sidebar: Daily AI Skill Challenge, Trending Jobs, Skill Improvement */}
            <aside className="space-y-4 lg:col-span-4">
              {/* Daily AI Skill Challenge Card */}
              <div className="rounded-xl border border-pink-500/30 bg-gradient-to-br from-zinc-900 via-zinc-900 to-pink-950/40 p-4 shadow-sm">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-pink-400">
                    <Flame className="h-4 w-4 text-pink-500" />
                    Daily AI Skill Challenge
                  </span>
                  <button
                    type="button"
                    onClick={handleNewChallenge}
                    className="text-[11px] font-semibold text-pink-300 hover:underline"
                  >
                    New Question
                  </button>
                </div>

                {challenge ? (
                  <form onSubmit={handleChallengeSubmit} className="mt-3 space-y-2.5">
                    <span className="inline-block rounded-full bg-pink-500/20 px-2.5 py-0.5 text-[11px] font-semibold text-pink-300">
                      Topic: {challenge.skill_topic}
                    </span>
                    <p className="text-xs font-medium leading-relaxed text-zinc-100">
                      {challenge.question}
                    </p>
                    <div className="space-y-1.5">
                      {(challenge.options || []).map((opt) => (
                        <label
                          key={opt}
                          className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-xs ${
                            selectedOption === opt
                              ? "border-pink-500 bg-pink-500/15 font-semibold text-white"
                              : "border-zinc-800 bg-zinc-950 text-zinc-300 hover:border-zinc-700"
                          }`}
                        >
                          <input
                            type="radio"
                            name="daily-challenge"
                            value={opt}
                            checked={selectedOption === opt}
                            onChange={(e) => setSelectedOption(e.target.value)}
                            disabled={Boolean(challengeResult)}
                            className="accent-pink-500"
                          />
                          <span>{opt}</span>
                        </label>
                      ))}
                    </div>

                    {challengeResult ? (
                      <div
                        className={`rounded-lg p-3 text-xs ${
                          challengeResult.is_correct
                            ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
                            : "bg-pink-500/15 text-pink-200 ring-1 ring-pink-500/30"
                        }`}
                      >
                        <p className="font-bold">
                          {challengeResult.is_correct
                            ? "Correct! Streak incremented."
                            : `Answer recorded. Correct: ${challengeResult.correct_answer}`}
                        </p>
                        <p className="mt-0.5 text-[11px]">
                          Current streak: {challengeResult.activity_streak} day(s)
                        </p>
                      </div>
                    ) : (
                      <button
                        type="submit"
                        disabled={!selectedOption}
                        className="w-full rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 py-2 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
                      >
                        Submit Answer & Boost Streak
                      </button>
                    )}
                  </form>
                ) : (
                  <p className="mt-2 text-xs text-zinc-400">
                    Loading daily challenge...
                  </p>
                )}
              </div>

              {/* Trending Jobs */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="flex items-center gap-1.5 text-sm font-bold text-white">
                  <TrendingUp className="h-4 w-4 text-pink-400" />
                  Trending Jobs
                </h3>
                <div className="mt-3 space-y-2.5">
                  {trendingJobs.length === 0 ? (
                    <p className="text-xs text-zinc-400">No trending jobs yet.</p>
                  ) : (
                    trendingJobs.map((tj) => (
                      <div
                        key={tj.job_id}
                        className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950/60 p-2.5"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-xs font-bold text-white">
                            {tj.title}
                          </p>
                          <p className="truncate text-[11px] text-zinc-400">
                            {tj.company?.company_name} · {tj.views_count} views
                          </p>
                        </div>
                        <button
                          type="button"
                          disabled={appliedJobIds.has(tj.job_id)}
                          onClick={() => handleApply(tj.job_id)}
                          className="ml-2 shrink-0 rounded bg-pink-500/15 px-2.5 py-1 text-[11px] font-semibold text-pink-300 hover:bg-pink-500/25 disabled:opacity-50"
                        >
                          {appliedJobIds.has(tj.job_id) ? "Applied" : "Apply"}
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Skill Improvement Suggestions */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="text-sm font-bold text-white">
                  Skill Improvement Roadmap
                </h3>
                <p className="mt-0.5 text-[11px] text-zinc-400">
                  Aggregated from {skillImprovement.total_matches_analyzed} AI job match(es)
                </p>
                <div className="mt-3 space-y-2">
                  {skillImprovement.missing_skills.length === 0 ? (
                    <p className="text-xs text-zinc-400">
                      No skill gaps detected across your matched jobs yet!
                    </p>
                  ) : (
                    skillImprovement.missing_skills.slice(0, 6).map((item) => (
                      <div
                        key={item.skill}
                        className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs"
                      >
                        <div className="flex items-center justify-between font-semibold text-zinc-100">
                          <span>{item.skill}</span>
                          <span className="text-[11px] text-pink-400">
                            {item.frequency} job(s)
                          </span>
                        </div>
                        <p className="mt-0.5 truncate text-[11px] text-zinc-400">
                          Needed for: {item.related_job_titles.join(", ")}
                        </p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </aside>
          </div>
        )}

        {/* TAB 2: 6-STAGE APPLICATION STATUS TRACKER */}
        {activeTab === "applications" && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-white">
              My Applications (6-Stage Pipeline)
            </h2>
            {applications.length === 0 ? (
              <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
                You haven&apos;t applied to any jobs yet. Explore the Job Feed to get started.
              </div>
            ) : (
              <div className="space-y-3">
                {applications.map((app) => {
                  const canWithdraw =
                    !app.is_withdrawn &&
                    app.status !== "Selected" &&
                    app.status !== "Rejected";
                  return (
                    <div
                      key={app.application_id}
                      className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <h3 className="text-sm font-bold text-white">
                            {app.job_title || `Job #${app.job_id}`}
                          </h3>
                          <p className="text-xs text-zinc-400">
                            {app.company_name || "Employer"} · Applied{" "}
                            {new Date(app.applied_at).toLocaleDateString()}
                          </p>
                        </div>

                        {canWithdraw && (
                          <button
                            type="button"
                            onClick={() => handleWithdraw(app.application_id)}
                            className="rounded-lg border border-rose-500/30 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/15"
                          >
                            Withdraw Application
                          </button>
                        )}
                      </div>

                      <div className="mt-4">
                        <StatusStepper
                          status={app.status}
                          isWithdrawn={app.is_withdrawn}
                        />
                      </div>

                      {app.interview_details && (
                        <div className="mt-3 rounded-lg border border-pink-500/30 bg-pink-950/20 p-3 text-xs text-zinc-200">
                          <span className="font-bold text-pink-300">
                            Interview Details:{" "}
                          </span>
                          {JSON.stringify(app.interview_details)}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 3: COMMUNITY POSTS */}
        {activeTab === "posts" && (
          <div className="mx-auto max-w-3xl">
            <FeedPostsSection
              currentUser={user}
              posts={posts}
              onReloadPosts={loadPosts}
            />
          </div>
        )}

        {/* TAB 4: SAVED JOBS & SAVED POSTS */}
        {activeTab === "saved" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="space-y-3">
              <h2 className="text-base font-bold text-white">
                Saved Jobs ({savedJobs.length})
              </h2>
              {savedJobs.length === 0 ? (
                <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-6 text-center text-xs text-zinc-400">
                  No bookmarked jobs yet.
                </div>
              ) : (
                savedJobs.map((job) => (
                  <div
                    key={job.job_id}
                    className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-bold text-white">
                          {job.title}
                        </h3>
                        <p className="text-xs text-zinc-400">
                          {job.company?.company_name} · {job.location}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => handleToggleSaveJob(job.job_id)}
                          className="rounded-lg border border-zinc-700 px-2.5 py-1 text-xs text-zinc-300 hover:border-pink-500/40"
                        >
                          Remove
                        </button>
                        <button
                          type="button"
                          disabled={appliedJobIds.has(job.job_id)}
                          onClick={() => handleApply(job.job_id)}
                          className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3 py-1 text-xs font-semibold text-white disabled:opacity-50"
                        >
                          {appliedJobIds.has(job.job_id) ? "Applied" : "Apply"}
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="space-y-3">
              <h2 className="text-base font-bold text-white">
                Saved Posts ({savedPosts.length})
              </h2>
              <FeedPostsSection
                currentUser={user}
                posts={savedPosts}
                savedPostsOnly
                onReloadPosts={loadPosts}
              />
            </div>
          </div>
        )}

        {/* TAB 5: CONNECTIONS NETWORK */}
        {activeTab === "network" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              {netStats && (
                <div className="grid grid-cols-3 gap-2 rounded-xl border border-zinc-800 bg-zinc-900 p-4 text-center shadow-sm">
                  <div>
                    <p className="text-lg font-extrabold text-white">
                      {netStats.connections_count}
                    </p>
                    <p className="text-[11px] text-zinc-400">Connections</p>
                  </div>
                  <div>
                    <p className="text-lg font-extrabold text-white">
                      {netStats.following_count}
                    </p>
                    <p className="text-[11px] text-zinc-400">Following</p>
                  </div>
                  <div>
                    <p className="text-lg font-extrabold text-pink-400">
                      {netStats.pending_incoming_count}
                    </p>
                    <p className="text-[11px] text-zinc-400">Requests</p>
                  </div>
                </div>
              )}

              {/* Pending Incoming Requests */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="text-sm font-bold text-white">
                  Incoming Requests ({pendingIncoming.length})
                </h3>
                <div className="mt-3 space-y-2">
                  {pendingIncoming.length === 0 ? (
                    <p className="text-xs text-zinc-400">No pending requests.</p>
                  ) : (
                    pendingIncoming.map((c) => (
                      <div
                        key={c.connection_id}
                        className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950 p-2.5"
                      >
                        <div>
                          <p className="text-xs font-bold text-white">
                            {c.sender?.company_name || c.sender?.name}
                          </p>
                          <p className="text-[11px] text-zinc-400">
                            {c.sender?.role}
                          </p>
                        </div>
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() =>
                              handleRespondConnection(c.connection_id, "Accepted")
                            }
                            className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white"
                          >
                            Accept
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleRespondConnection(c.connection_id, "Rejected")
                            }
                            className="rounded border border-zinc-700 px-2.5 py-1 text-[11px] text-zinc-300"
                          >
                            Ignore
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Active Connections & Following */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="flex items-center gap-1.5 text-sm font-bold text-white">
                  <UserCheck className="h-4 w-4 text-pink-400" />
                  My Network ({connections.length})
                </h3>
                <div className="mt-3 space-y-2">
                  {connections.length === 0 ? (
                    <p className="text-xs text-zinc-400">
                      Connect with peers or follow verified companies on the right.
                    </p>
                  ) : (
                    connections.map((c) => {
                      const other =
                        c.sender_id === user?.user_id ? c.receiver : c.sender;
                      return (
                        <div
                          key={c.connection_id}
                          className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2"
                        >
                          <div>
                            <p className="text-xs font-semibold text-white">
                              {other?.company_name || other?.name}
                            </p>
                            <p className="text-[11px] text-zinc-400">
                              {other?.role} · {c.connection_type}
                            </p>
                          </div>
                          {other?.badge_type && other.badge_type !== "None" && (
                            <BadgePill badgeType={other.badge_type} />
                          )}
                        </div>
                      );
                    })
                  )}
                  {pendingOutgoing.length > 0 && (
                    <p className="pt-2 text-[11px] text-zinc-500">
                      {pendingOutgoing.length} outgoing request(s) pending approval.
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Suggestions */}
            <div className="space-y-3 lg:col-span-7">
              <h3 className="text-sm font-bold text-white">
                Suggested Professionals & Employers
              </h3>
              {suggestions.length === 0 ? (
                <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-6 text-center text-xs text-zinc-400">
                  No new suggestions available right now.
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {suggestions.map((s) => (
                    <div
                      key={s.user_id}
                      className="flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h4 className="text-sm font-bold text-white">
                              {s.company_name || s.name}
                            </h4>
                            <p className="text-xs text-zinc-400">
                              {s.role} · {s.headline || s.industry || s.location || "Member"}
                            </p>
                          </div>
                          {s.badge_type && s.badge_type !== "None" && (
                            <BadgePill badgeType={s.badge_type} />
                          )}
                        </div>
                      </div>

                      <div className="mt-4 flex gap-2">
                        <button
                          type="button"
                          onClick={() => handleConnect(s.user_id, "Connect")}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3 py-1.5 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400"
                        >
                          <UserPlus className="h-3.5 w-3.5" />
                          Connect
                        </button>
                        {s.role === "Administration" && (
                          <button
                            type="button"
                            onClick={() => handleConnect(s.user_id, "Follow")}
                            className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs font-semibold text-zinc-200 hover:border-pink-500/40 hover:text-pink-300"
                          >
                            Follow
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 6: DIRECT INBOX */}
        {activeTab === "messages" && (
          <MessagingPanel
            currentUser={user}
            onUnreadCountChange={setUnreadMessages}
          />
        )}

        {/* TAB 7: PROFILE & AI RESUME AUTO-FILL */}
        {activeTab === "profile" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              {/* Completion Score Card */}
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-white">
                    Profile Completion Score
                  </h3>
                  <span className="text-lg font-extrabold text-pink-400">
                    {employeeProfile?.profile_completion_score ?? 0}%
                  </span>
                </div>
                <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-zinc-800">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-pink-500 to-rose-400 transition-all"
                    style={{
                      width: `${employeeProfile?.profile_completion_score ?? 0}%`,
                    }}
                  />
                </div>
                <p className="mt-2 text-xs text-zinc-400">
                  Quiz (20%) + Headline (10%) + Location (10%) + Education (15%) + Skills (15%) + Experience (15%) + Resume (15%).
                </p>
              </div>

              {/* Gemini AI PDF Resume Auto-Fill */}
              <div className="rounded-xl border border-pink-500/30 bg-pink-950/20 p-5 shadow-sm">
                <h3 className="flex items-center gap-2 text-sm font-bold text-white">
                  <Sparkles className="h-4 w-4 text-pink-400" />
                  AI Resume PDF Parser
                </h3>
                <p className="mt-1 text-xs text-zinc-300">
                  Upload your PDF resume to auto-fill headline, skills, education, and experience via Gemini AI.
                </p>
                <label className="mt-3 flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-pink-500/40 bg-zinc-950 px-4 py-4 text-xs font-semibold text-pink-300 hover:border-pink-400">
                  <Upload className="h-4 w-4" />
                  {uploadingResume
                    ? "Parsing PDF with Gemini AI..."
                    : "Upload Resume PDF (.pdf, .doc, .docx)"}
                  <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    className="hidden"
                    onChange={(e) => handleResumeUpload(e.target.files?.[0])}
                  />
                </label>

                {employeeProfile?.resume_url && (
                  <a
                    href={buildMediaUrl(employeeProfile.resume_url)}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-pink-400 underline"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                    View Uploaded Resume
                  </a>
                )}
              </div>

              {/* Assessment Quiz Summary */}
              {employeeProfile?.quiz && (
                <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm text-xs text-zinc-300 space-y-1.5">
                  <h3 className="text-sm font-bold text-white">
                    Employee Assessment Quiz
                  </h3>
                  <p>
                    <span className="font-semibold text-zinc-100">Preferred Role:</span>{" "}
                    {employeeProfile.quiz.preferred_role}
                  </p>
                  <p>
                    <span className="font-semibold text-zinc-100">Qualifications:</span>{" "}
                    {employeeProfile.quiz.qualifications}
                  </p>
                  <p>
                    <span className="font-semibold text-zinc-100">Experience:</span>{" "}
                    {employeeProfile.quiz.work_experience_years} year(s)
                  </p>
                  <p>
                    <span className="font-semibold text-zinc-100">Expected Salary:</span>{" "}
                    {employeeProfile.quiz.expected_salary}
                  </p>
                  <p>
                    <span className="font-semibold text-zinc-100">Preferred Location:</span>{" "}
                    {employeeProfile.quiz.preferred_location}
                  </p>
                </div>
              )}
            </div>

            {/* Editable Profile Form */}
            <form
              onSubmit={handleSaveProfile}
              className="space-y-4 rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm lg:col-span-7"
            >
              <h3 className="text-sm font-bold text-white">
                Edit Profile Details
              </h3>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">
                    Full Name
                  </label>
                  <input
                    type="text"
                    value={profName}
                    onChange={(e) => setProfName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">
                    Location
                  </label>
                  <input
                    type="text"
                    value={profLocation}
                    onChange={(e) => setProfLocation(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Professional Headline
                  </label>
                  <input
                    type="text"
                    value={profHeadline}
                    onChange={(e) => setProfHeadline(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Skills (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={profSkills}
                    onChange={(e) => setProfSkills(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Education (one per line)
                  </label>
                  <textarea
                    rows={3}
                    value={profEducation}
                    onChange={(e) => setProfEducation(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 p-2.5 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Work Experience (one per line)
                  </label>
                  <textarea
                    rows={3}
                    value={profExperience}
                    onChange={(e) => setProfExperience(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 p-2.5 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
              </div>
              <button
                type="submit"
                className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-5 py-2 text-xs font-bold text-white hover:from-pink-500 hover:to-rose-400"
              >
                Save Profile & Recalculate Score
              </button>
            </form>
          </div>
        )}
      </main>
    </div>
  );
}
