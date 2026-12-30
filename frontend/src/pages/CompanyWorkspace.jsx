import { useCallback, useEffect, useState } from "react";
import {
  Briefcase,
  Building2,
  CheckCircle2,
  Edit3,
  FileCheck2,
  Lock,
  MessageSquare,
  Plus,
  Sparkles,
  Trash2,
  Unlock,
  Upload,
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
  { id: "jobs", label: "Jobs & Applicants", icon: Briefcase },
  { id: "posts", label: "Company Feed", icon: Sparkles },
  { id: "network", label: "Company Network", icon: Users },
  { id: "messages", label: "Inbox", icon: MessageSquare },
  { id: "profile", label: "Company Profile & Docs", icon: Building2 },
];

const NEXT_STAGE_MAP = {
  Applied: ["Under Review", "Rejected"],
  "Under Review": ["Shortlisted", "Rejected"],
  Shortlisted: ["Interview Scheduled", "Rejected"],
  "Interview Scheduled": ["Selected", "Rejected"],
  Selected: [],
  Rejected: [],
};

export function CompanyWorkspace() {
  const { user, companyProfile, refreshMe, signOut } = useAuth();
  const [activeTab, setActiveTab] = useState("jobs");

  const [unreadMessages, setUnreadMessages] = useState(0);
  const [notifications, setNotifications] = useState([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);

  // Jobs & Applicants
  const [jobs, setJobs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [applicants, setApplicants] = useState([]);
  const [loadingApplicants, setLoadingApplicants] = useState(false);

  // Job Create/Edit Form
  const [editingJobId, setEditingJobId] = useState(null);
  const [jobTitle, setJobTitle] = useState("");
  const [jobDesc, setJobDesc] = useState("");
  const [jobSkills, setJobSkills] = useState("");
  const [jobQuals, setJobQuals] = useState("");
  const [jobType, setJobType] = useState("Full-Time");
  const [jobSalaryMin, setJobSalaryMin] = useState("");
  const [jobSalaryMax, setJobSalaryMax] = useState("");
  const [jobLocation, setJobLocation] = useState("");
  const [jobVacancies, setJobVacancies] = useState("1");

  // Interview schedule modal state
  const [interviewTargetApp, setInterviewTargetApp] = useState(null);
  const [interviewDate, setInterviewDate] = useState("");
  const [interviewTime, setInterviewTime] = useState("");
  const [interviewMode, setInterviewMode] = useState("Video Call");
  const [interviewLink, setInterviewLink] = useState("");

  // Posts
  const [posts, setPosts] = useState([]);

  // Networking (Company-only + read-only Employee talent view with NO connect/follow)
  const [connections, setConnections] = useState([]);
  const [pendingIncoming, setPendingIncoming] = useState([]);
  const [companySuggestions, setCompanySuggestions] = useState([]);
  const [talentPreview, setTalentPreview] = useState([]);

  // Company profile edit & doc upload
  const [compName, setCompName] = useState(companyProfile?.company_name || "");
  const [compWebsite, setCompWebsite] = useState(companyProfile?.website || "");
  const [compIndustry, setCompIndustry] = useState(companyProfile?.industry || "");
  const [compSize, setCompSize] = useState(companyProfile?.company_size || "11-50");
  const [compDesc, setCompDesc] = useState(companyProfile?.description || "");
  const [compStartup, setCompStartup] = useState(Boolean(companyProfile?.is_startup));
  const [docType, setDocType] = useState("Tax License");
  const [docExpiry, setDocExpiry] = useState("");
  const [uploadingDoc, setUploadingDoc] = useState(false);

  const [banner, setBanner] = useState({ type: "", text: "" });
  const showNotice = (text, type = "info") => setBanner({ type, text });

  useEffect(() => {
    setCompName(companyProfile?.company_name || "");
    setCompWebsite(companyProfile?.website || "");
    setCompIndustry(companyProfile?.industry || "");
    setCompSize(companyProfile?.company_size || "11-50");
    setCompDesc(companyProfile?.description || "");
    setCompStartup(Boolean(companyProfile?.is_startup));
  }, [companyProfile]);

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
      // ignore
    }
  }, []);

  const loadMyJobs = useCallback(async () => {
    try {
      const rows = await api.getMyCompanyJobs();
      setJobs(rows || []);
      if (rows?.length > 0 && !selectedJobId) {
        setSelectedJobId(rows[0].job_id);
      }
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, [selectedJobId]);

  const loadApplicants = useCallback(async (jobId) => {
    if (!jobId) {
      setApplicants([]);
      return;
    }
    setLoadingApplicants(true);
    try {
      const rows = await api.getJobApplications(jobId, { include_withdrawn: true });
      setApplicants(rows || []);
    } catch (err) {
      showNotice(err.message, "error");
    } finally {
      setLoadingApplicants(false);
    }
  }, []);

  const loadPosts = useCallback(async () => {
    try {
      const rows = await api.listPosts();
      setPosts(rows || []);
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, []);

  const loadNetworking = useCallback(async () => {
    try {
      const [accepted, incoming, sugg, employees] = await Promise.all([
        api.listConnections({ status: "Accepted" }),
        api.listConnections({ status: "Pending", direction: "incoming" }),
        api.getConnectionSuggestions(20),
        api.listEmployees({ limit: 8 }),
      ]);
      setConnections(accepted || []);
      setPendingIncoming(incoming || []);
      setCompanySuggestions(
        (sugg || []).filter((item) => item.role === "Administration")
      );
      setTalentPreview(employees || []);
    } catch (err) {
      showNotice(err.message, "error");
    }
  }, []);

  useEffect(() => {
    loadNotificationsAndUnread();
    loadMyJobs();
    loadPosts();
    loadNetworking();
  }, [loadNotificationsAndUnread, loadMyJobs, loadPosts, loadNetworking]);

  useEffect(() => {
    if (selectedJobId) {
      loadApplicants(selectedJobId);
    }
  }, [selectedJobId, loadApplicants]);

  const resetJobForm = () => {
    setEditingJobId(null);
    setJobTitle("");
    setJobDesc("");
    setJobSkills("");
    setJobQuals("");
    setJobType("Full-Time");
    setJobSalaryMin("");
    setJobSalaryMax("");
    setJobLocation("");
    setJobVacancies("1");
  };

  const startEditJob = (job) => {
    setEditingJobId(job.job_id);
    setJobTitle(job.title);
    setJobDesc(job.description);
    setJobSkills((job.required_skills || []).join(", "));
    setJobQuals(job.qualifications || "");
    setJobType(job.job_type);
    setJobSalaryMin(job.salary_min ?? "");
    setJobSalaryMax(job.salary_max ?? "");
    setJobLocation(job.location || "");
    setJobVacancies(String(job.vacancies || 1));
  };

  const handleSaveJob = async (e) => {
    e.preventDefault();
    const payload = {
      title: jobTitle.trim(),
      description: jobDesc.trim(),
      required_skills: jobSkills
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean),
      qualifications: jobQuals.trim() || null,
      job_type: jobType,
      salary_min: jobSalaryMin !== "" ? Number(jobSalaryMin) : null,
      salary_max: jobSalaryMax !== "" ? Number(jobSalaryMax) : null,
      location: jobLocation.trim(),
      vacancies: Number(jobVacancies) || 1,
    };

    try {
      if (editingJobId) {
        await api.updateJob(editingJobId, payload);
        showNotice("Job posting updated.", "success");
      } else {
        const created = await api.createJob(payload);
        setSelectedJobId(created.job_id);
        showNotice("Job posting published!", "success");
      }
      resetJobForm();
      await loadMyJobs();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleToggleJobStatus = async (job) => {
    const nextStatus = job.status === "Open" ? "Closed" : "Open";
    try {
      await api.updateJobStatus(job.job_id, nextStatus);
      showNotice(`Job status updated to ${nextStatus}.`, "info");
      await loadMyJobs();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleDeleteJob = async (jobId) => {
    try {
      await api.deleteJob(jobId);
      if (selectedJobId === jobId) {
        setSelectedJobId(null);
      }
      showNotice("Job deleted.", "info");
      await loadMyJobs();
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleStatusTransition = async (application, nextStatus) => {
    if (nextStatus === "Interview Scheduled") {
      setInterviewTargetApp(application);
      return;
    }
    try {
      await api.updateApplicationStatus(application.application_id, {
        status: nextStatus,
      });
      showNotice(`Application moved to '${nextStatus}'.`, "success");
      await loadApplicants(selectedJobId);
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleConfirmInterview = async (e) => {
    e.preventDefault();
    if (!interviewTargetApp) return;
    try {
      await api.updateApplicationStatus(interviewTargetApp.application_id, {
        status: "Interview Scheduled",
        interview_details: {
          date: interviewDate,
          time: interviewTime,
          mode: interviewMode,
          meeting_link: interviewLink.trim() || undefined,
        },
      });
      setInterviewTargetApp(null);
      setInterviewDate("");
      setInterviewTime("");
      setInterviewLink("");
      showNotice("Interview scheduled and candidate notified.", "success");
      await loadApplicants(selectedJobId);
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleConnectCompany = async (receiverId, connectionType) => {
    try {
      await api.sendConnectionOrFollow({
        receiver_id: receiverId,
        connection_type: connectionType,
      });
      showNotice(
        connectionType === "Follow"
          ? "Following company!"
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

  const handleSaveCompanyProfile = async (e) => {
    e.preventDefault();
    try {
      await api.updateMyCompanyProfile({
        company_name: compName.trim(),
        website: compWebsite.trim() || null,
        industry: compIndustry.trim() || null,
        company_size: compSize.trim() || null,
        description: compDesc.trim() || null,
        is_startup: compStartup,
      });
      await refreshMe();
      showNotice("Company profile updated.", "success");
    } catch (err) {
      showNotice(err.message, "error");
    }
  };

  const handleUploadCompanyDoc = async (file) => {
    if (!file) return;
    setUploadingDoc(true);
    try {
      const doc = await api.uploadCompanyDocument(file, docType, docExpiry);
      await refreshMe();
      showNotice(
        doc.flagged_for_admin_review
          ? "Document uploaded and flagged (< 18 months validity) for Admin review."
          : "Document uploaded and pre-screened for Admin review.",
        doc.flagged_for_admin_review ? "info" : "success"
      );
    } catch (err) {
      showNotice(err.message, "error");
    } finally {
      setUploadingDoc(false);
    }
  };

  const tabsWithBadges = TABS.map((t) =>
    t.id === "messages" ? { ...t, badge: unreadMessages } : t
  );

  const selectedJob = jobs.find((j) => j.job_id === selectedJobId) || null;

  return (
    <div className="min-h-screen bg-neutral-950 text-zinc-100">
      <Navbar
        user={user}
        companyProfile={companyProfile}
        tabs={tabsWithBadges}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        unreadMessages={unreadMessages}
        unreadNotifications={unreadNotifications}
        notifications={notifications}
        onMarkNotificationRead={async (id) => {
          await api.markNotificationRead(id);
          await loadNotificationsAndUnread();
        }}
        onMarkAllNotificationsRead={async () => {
          await api.markAllNotificationsRead();
          await loadNotificationsAndUnread();
        }}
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

        {/* TAB 1: JOB POSTING MANAGER + APPLICANT VIEWER */}
        {activeTab === "jobs" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            {/* Left Column: Job Form & Posted Jobs List */}
            <div className="space-y-5 lg:col-span-5">
              <form
                onSubmit={handleSaveJob}
                className="space-y-3 rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <h2 className="flex items-center gap-1.5 text-sm font-bold text-white">
                    <Plus className="h-4 w-4 text-pink-400" />
                    {editingJobId ? "Edit Job Posting" : "Create Job Posting"}
                  </h2>
                  {editingJobId && (
                    <button
                      type="button"
                      onClick={resetJobForm}
                      className="text-xs font-semibold text-zinc-400 hover:text-white"
                    >
                      Cancel Edit
                    </button>
                  )}
                </div>

                <input
                  type="text"
                  required
                  minLength={2}
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                  placeholder="Job Title (e.g. Senior FastAPI Engineer) *"
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />
                <textarea
                  rows={3}
                  required
                  minLength={10}
                  value={jobDesc}
                  onChange={(e) => setJobDesc(e.target.value)}
                  placeholder="Role description & responsibilities (min 10 chars) *"
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 p-2.5 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />
                <input
                  type="text"
                  required
                  value={jobSkills}
                  onChange={(e) => setJobSkills(e.target.value)}
                  placeholder="Required Skills * (e.g. Python, FastAPI, SQL)"
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />
                <div className="grid grid-cols-2 gap-2">
                  <select
                    value={jobType}
                    onChange={(e) => setJobType(e.target.value)}
                    className="rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-2 text-xs text-white focus:border-pink-500 focus:outline-none"
                  >
                    <option value="Full-Time">Full-Time</option>
                    <option value="Part-Time">Part-Time</option>
                    <option value="Internship">Internship</option>
                  </select>
                  <input
                    type="text"
                    required
                    value={jobLocation}
                    onChange={(e) => setJobLocation(e.target.value)}
                    placeholder="Location *"
                    className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    type="number"
                    min="0"
                    value={jobSalaryMin}
                    onChange={(e) => setJobSalaryMin(e.target.value)}
                    placeholder="Min Salary"
                    className="rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-2 text-xs text-white placeholder-zinc-500"
                  />
                  <input
                    type="number"
                    min="0"
                    value={jobSalaryMax}
                    onChange={(e) => setJobSalaryMax(e.target.value)}
                    placeholder="Max Salary"
                    className="rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-2 text-xs text-white placeholder-zinc-500"
                  />
                  <input
                    type="number"
                    min="1"
                    value={jobVacancies}
                    onChange={(e) => setJobVacancies(e.target.value)}
                    placeholder="Vacancies"
                    className="rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-2 text-xs text-white placeholder-zinc-500"
                  />
                </div>
                <input
                  type="text"
                  value={jobQuals}
                  onChange={(e) => setJobQuals(e.target.value)}
                  placeholder="Qualifications (e.g. B.Tech / MCA)"
                  className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />

                <button
                  type="submit"
                  className="w-full rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 py-2 text-xs font-bold text-white hover:from-pink-500 hover:to-rose-400"
                >
                  {editingJobId ? "Save Job Changes" : "Publish Job"}
                </button>
              </form>

              {/* Posted Jobs List */}
              <div className="space-y-2.5">
                <h3 className="text-sm font-bold text-white">
                  My Job Postings ({jobs.length})
                </h3>
                {jobs.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-6 text-center text-xs text-zinc-400">
                    No jobs posted yet. Create your first opening above.
                  </div>
                ) : (
                  jobs.map((job) => {
                    const selected = selectedJobId === job.job_id;
                    return (
                      <div
                        key={job.job_id}
                        className={`rounded-xl border bg-zinc-900 p-4 shadow-sm transition ${
                          selected
                            ? "border-pink-500 ring-1 ring-pink-500/40"
                            : "border-zinc-800"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <button
                            type="button"
                            onClick={() => setSelectedJobId(job.job_id)}
                            className="text-left"
                          >
                            <h4 className="text-sm font-bold text-white hover:text-pink-400">
                              {job.title}
                            </h4>
                            <p className="text-[11px] text-zinc-400">
                              {job.job_type} · {job.location} · {job.views_count} views
                            </p>
                          </button>

                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                              job.status === "Open"
                                ? "bg-emerald-500/15 text-emerald-300"
                                : "bg-zinc-800 text-zinc-400"
                            }`}
                          >
                            {job.status}
                          </span>
                        </div>

                        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-zinc-800 pt-2.5">
                          <button
                            type="button"
                            onClick={() => setSelectedJobId(job.job_id)}
                            className="rounded bg-pink-500/15 px-2.5 py-1 text-[11px] font-semibold text-pink-300 hover:bg-pink-500/25"
                          >
                            View Applicants
                          </button>
                          <button
                            type="button"
                            onClick={() => startEditJob(job)}
                            className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2 py-1 text-[11px] text-zinc-300 hover:border-pink-500/40"
                          >
                            <Edit3 className="h-3 w-3" /> Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => handleToggleJobStatus(job)}
                            className="inline-flex items-center gap-1 rounded border border-zinc-700 px-2 py-1 text-[11px] text-zinc-300 hover:border-pink-500/40"
                          >
                            {job.status === "Open" ? (
                              <>
                                <Lock className="h-3 w-3" /> Close
                              </>
                            ) : (
                              <>
                                <Unlock className="h-3 w-3" /> Reopen
                              </>
                            )}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteJob(job.job_id)}
                            className="ml-auto rounded border border-rose-500/30 p-1 text-rose-400 hover:bg-rose-500/15"
                            title="Delete job"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>

            {/* Right Column: Applicant Viewer (Resume + Assessment Quiz + 6-State Controls) */}
            <div className="space-y-4 lg:col-span-7">
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm">
                <h2 className="text-base font-bold text-white">
                  Applicant Viewer
                  {selectedJob ? ` — ${selectedJob.title}` : ""}
                </h2>
                <p className="mt-0.5 text-xs text-zinc-400">
                  Review candidate resumes, 8-field Employee Assessment Quiz results, and advance applicants through the 6-state pipeline.
                </p>

                {!selectedJob ? (
                  <p className="py-10 text-center text-xs text-zinc-500">
                    Select a job posting on the left to review applicants.
                  </p>
                ) : loadingApplicants ? (
                  <p className="py-10 text-center text-xs text-zinc-500">
                    Loading applicants...
                  </p>
                ) : applicants.length === 0 ? (
                  <p className="py-10 text-center text-xs text-zinc-500">
                    No applications received for this job yet.
                  </p>
                ) : (
                  <div className="mt-4 space-y-4">
                    {applicants.map((app) => {
                      const nextStates = app.is_withdrawn
                        ? []
                        : NEXT_STAGE_MAP[app.status] || [];
                      return (
                        <div
                          key={app.application_id}
                          className="rounded-xl border border-zinc-800 bg-zinc-950/60 p-4"
                        >
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <div>
                              <h3 className="text-sm font-bold text-white">
                                {app.applicant_name || `Candidate #${app.employee_id}`}
                              </h3>
                              <p className="text-xs text-zinc-400">
                                {app.applicant_headline || "Job Seeker"}
                                {app.applicant_location
                                  ? ` · ${app.applicant_location}`
                                  : ""}
                                {app.applicant_completion_score != null
                                  ? ` · Profile ${app.applicant_completion_score}%`
                                  : ""}
                              </p>
                            </div>

                            <a
                              href={buildMediaUrl(app.resume_url)}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 rounded-lg border border-pink-500/30 bg-pink-500/15 px-3 py-1.5 text-xs font-semibold text-pink-300 hover:bg-pink-500/25"
                            >
                              <FileCheck2 className="h-3.5 w-3.5" />
                              View Resume
                            </a>
                          </div>

                          {/* Candidate Skills */}
                          {app.applicant_skills?.length > 0 && (
                            <div className="mt-2.5 flex flex-wrap gap-1">
                              {app.applicant_skills.map((skill) => (
                                <span
                                  key={skill}
                                  className="rounded-full bg-zinc-800 px-2 py-0.5 text-[11px] font-medium text-zinc-200"
                                >
                                  {skill}
                                </span>
                              ))}
                            </div>
                          )}

                          {/* Candidate Employee Assessment Quiz Results */}
                          {app.applicant_quiz && (
                            <div className="mt-3 rounded-lg border border-zinc-800 bg-zinc-900 p-3 text-xs">
                              <p className="font-bold text-pink-300">
                                Assessment Quiz Results
                              </p>
                              <div className="mt-1.5 grid grid-cols-1 gap-1.5 sm:grid-cols-2 text-zinc-300">
                                <p>
                                  <span className="font-semibold text-white">Qualifications:</span>{" "}
                                  {app.applicant_quiz.qualifications}
                                </p>
                                <p>
                                  <span className="font-semibold text-white">Experience:</span>{" "}
                                  {app.applicant_quiz.work_experience_years} yr(s)
                                </p>
                                <p>
                                  <span className="font-semibold text-white">Preferred Role:</span>{" "}
                                  {app.applicant_quiz.preferred_role}
                                </p>
                                <p>
                                  <span className="font-semibold text-white">Expected Salary:</span>{" "}
                                  {app.applicant_quiz.expected_salary}
                                </p>
                                <p>
                                  <span className="font-semibold text-white">Preferred Location:</span>{" "}
                                  {app.applicant_quiz.preferred_location}
                                </p>
                                <p>
                                  <span className="font-semibold text-white">Quiz Skills:</span>{" "}
                                  {(app.applicant_quiz.tech_nontech_skills || []).join(", ")}
                                </p>
                              </div>
                            </div>
                          )}

                          {/* Status Tracker + Transition Buttons */}
                          <div className="mt-3 space-y-2 border-t border-zinc-800 pt-3">
                            <StatusStepper
                              status={app.status}
                              isWithdrawn={app.is_withdrawn}
                            />

                            {nextStates.length > 0 && (
                              <div className="flex flex-wrap gap-2 pt-1">
                                {nextStates.map((ns) => (
                                  <button
                                    key={ns}
                                    type="button"
                                    onClick={() => handleStatusTransition(app, ns)}
                                    className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                                      ns === "Rejected"
                                        ? "border border-rose-500/30 text-rose-300 hover:bg-rose-500/15"
                                        : ns === "Selected"
                                        ? "bg-emerald-600 text-white hover:bg-emerald-500"
                                        : "bg-gradient-to-r from-pink-600 to-rose-500 text-white hover:from-pink-500 hover:to-rose-400"
                                    }`}
                                  >
                                    Move to {ns}
                                  </button>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: COMPANY FEED */}
        {activeTab === "posts" && (
          <div className="mx-auto max-w-3xl">
            <FeedPostsSection
              currentUser={user}
              posts={posts}
              onReloadPosts={loadPosts}
            />
          </div>
        )}

        {/* TAB 3: COMPANY-ONLY NETWORKING (BR-05 ENFORCED) */}
        {activeTab === "network" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="text-sm font-bold text-white">
                  Incoming Company Requests ({pendingIncoming.length})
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

              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm">
                <h3 className="text-sm font-bold text-white">
                  Partner & Follower Network ({connections.length})
                </h3>
                <div className="mt-3 space-y-2">
                  {connections.length === 0 ? (
                    <p className="text-xs text-zinc-400">
                      Connect or follow peer companies on the right.
                    </p>
                  ) : (
                    connections.map((c) => {
                      const other =
                        c.sender_id === user?.user_id ? c.receiver : c.sender;
                      return (
                        <div
                          key={c.connection_id}
                          className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs"
                        >
                          <div>
                            <p className="font-semibold text-white">
                              {other?.company_name || other?.name}
                            </p>
                            <p className="text-[11px] text-zinc-400">
                              {other?.role} · {c.connection_type}
                            </p>
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            </div>

            <div className="space-y-6 lg:col-span-7">
              {/* Peer Companies (Connect/Follow Allowed) */}
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-white">
                  Peer Companies (Connect & Follow)
                </h3>
                {companySuggestions.length === 0 ? (
                  <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-6 text-center text-xs text-zinc-400">
                    No other companies to connect with right now.
                  </div>
                ) : (
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    {companySuggestions.map((comp) => (
                      <div
                        key={comp.user_id}
                        className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h4 className="text-sm font-bold text-white">
                              {comp.company_name || comp.name}
                            </h4>
                            <p className="text-xs text-zinc-400">
                              {comp.industry || "Employer"}
                            </p>
                          </div>
                          {comp.badge_type && comp.badge_type !== "None" && (
                            <BadgePill badgeType={comp.badge_type} />
                          )}
                        </div>
                        <div className="mt-4 flex gap-2">
                          <button
                            type="button"
                            onClick={() =>
                              handleConnectCompany(comp.user_id, "Connect")
                            }
                            className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3 py-1.5 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400"
                          >
                            <UserPlus className="h-3.5 w-3.5" />
                            Connect
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              handleConnectCompany(comp.user_id, "Follow")
                            }
                            className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs font-semibold text-zinc-200 hover:border-pink-500/40 hover:text-pink-300"
                          >
                            Follow
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* BR-05 UI Enforcement: Employee Talent Preview with NO Follow/Connect Buttons */}
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-bold text-white">
                    Talent Directory Preview
                  </h3>
                  <span className="rounded-full bg-pink-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-pink-300 ring-1 ring-pink-500/30">
                    BR-05: Companies cannot follow/connect with Employees
                  </span>
                </div>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {talentPreview.map((emp) => (
                    <div
                      key={emp.employee_id}
                      className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
                    >
                      <h4 className="text-sm font-bold text-white">
                        {emp.name}
                      </h4>
                      <p className="text-xs text-zinc-400">
                        {emp.headline || "Job Seeker"}
                        {emp.location ? ` · ${emp.location}` : ""}
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1">
                        {(emp.skills || []).slice(0, 4).map((s) => (
                          <span
                            key={s}
                            className="rounded bg-zinc-800 px-2 py-0.5 text-[11px] text-zinc-300"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                      <button
                        type="button"
                        onClick={() => setActiveTab("messages")}
                        className="mt-3 text-xs font-semibold text-pink-400 hover:underline"
                      >
                        Message via Inbox →
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: DIRECT INBOX */}
        {activeTab === "messages" && (
          <MessagingPanel
            currentUser={user}
            onUnreadCountChange={setUnreadMessages}
          />
        )}

        {/* TAB 5: COMPANY PROFILE & VERIFICATION DOCUMENTS */}
        {activeTab === "profile" && (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <form
              onSubmit={handleSaveCompanyProfile}
              className="space-y-4 rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm lg:col-span-6"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">
                  Company Profile
                </h3>
                {companyProfile && (
                  <BadgePill
                    badgeType={companyProfile.badge_type}
                    verificationStatus={companyProfile.verification_status}
                  />
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Company Name
                  </label>
                  <input
                    type="text"
                    value={compName}
                    onChange={(e) => setCompName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">
                    Industry
                  </label>
                  <input
                    type="text"
                    value={compIndustry}
                    onChange={(e) => setCompIndustry(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">
                    Company Size
                  </label>
                  <input
                    type="text"
                    value={compSize}
                    onChange={(e) => setCompSize(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Website
                  </label>
                  <input
                    type="text"
                    value={compWebsite}
                    onChange={(e) => setCompWebsite(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Description
                  </label>
                  <textarea
                    rows={3}
                    value={compDesc}
                    onChange={(e) => setCompDesc(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 p-2.5 text-sm text-white focus:border-pink-500 focus:outline-none"
                  />
                </div>
                <label className="flex items-center gap-2 text-xs font-semibold text-zinc-300 sm:col-span-2">
                  <input
                    type="checkbox"
                    checked={compStartup}
                    onChange={(e) => setCompStartup(e.target.checked)}
                    className="h-4 w-4 rounded border-zinc-700 bg-zinc-950 accent-pink-500"
                  />
                  Registered Startup
                </label>
              </div>

              <button
                type="submit"
                className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-5 py-2 text-xs font-bold text-white hover:from-pink-500 hover:to-rose-400"
              >
                Save Company Profile
              </button>
            </form>

            <div className="space-y-4 lg:col-span-6">
              <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-sm">
                <h3 className="text-sm font-bold text-white">
                  Verification Documents
                </h3>
                <div className="mt-3 space-y-2">
                  {(companyProfile?.documents || []).map((doc) => (
                    <div
                      key={doc.document_id}
                      className="rounded-lg border border-zinc-800 bg-zinc-950 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-white">
                          {doc.document_type}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            doc.flagged_for_admin_review
                              ? "bg-amber-500/15 text-amber-300"
                              : "bg-emerald-500/15 text-emerald-300"
                          }`}
                        >
                          {doc.verification_status}
                        </span>
                      </div>
                      {doc.ai_verification_notes && (
                        <p className="mt-1 text-[11px] text-zinc-400">
                          {doc.ai_verification_notes}
                        </p>
                      )}
                      <a
                        href={buildMediaUrl(doc.file_url)}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold text-pink-400 underline"
                      >
                        <CheckCircle2 className="h-3 w-3" /> Open Document
                      </a>
                    </div>
                  ))}
                </div>

                <div className="mt-4 space-y-3 border-t border-zinc-800 pt-4">
                  <p className="text-xs font-bold text-white">
                    Upload Additional Verification Document
                  </p>
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      type="text"
                      value={docType}
                      onChange={(e) => setDocType(e.target.value)}
                      placeholder="Document Type"
                      className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-white"
                    />
                    <input
                      type="date"
                      value={docExpiry}
                      onChange={(e) => setDocExpiry(e.target.value)}
                      className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-white"
                    />
                  </div>
                  <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-pink-500/40 bg-zinc-950 px-4 py-3 text-xs font-semibold text-pink-300 hover:border-pink-400">
                    <Upload className="h-4 w-4 text-pink-400" />
                    {uploadingDoc
                      ? "Uploading & AI Pre-screening..."
                      : "Upload PDF / PNG / JPG"}
                    <input
                      type="file"
                      accept=".pdf,.png,.jpg,.jpeg"
                      className="hidden"
                      onChange={(e) => handleUploadCompanyDoc(e.target.files?.[0])}
                    />
                  </label>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Interview Scheduling Modal */}
      {interviewTargetApp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <form
            onSubmit={handleConfirmInterview}
            className="w-full max-w-md space-y-3 rounded-xl border border-zinc-800 bg-zinc-900 p-5 shadow-2xl"
          >
            <h3 className="text-sm font-bold text-white">
              Schedule Interview — {interviewTargetApp.applicant_name}
            </h3>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="date"
                required
                value={interviewDate}
                onChange={(e) => setInterviewDate(e.target.value)}
                className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white"
              />
              <input
                type="text"
                required
                value={interviewTime}
                onChange={(e) => setInterviewTime(e.target.value)}
                placeholder="11:00 AM IST"
                className="rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500"
              />
            </div>
            <input
              type="text"
              value={interviewMode}
              onChange={(e) => setInterviewMode(e.target.value)}
              placeholder="Mode (Video Call / Onsite)"
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500"
            />
            <input
              type="text"
              value={interviewLink}
              onChange={(e) => setInterviewLink(e.target.value)}
              placeholder="Optional meeting URL or address"
              className="w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-xs text-white placeholder-zinc-500"
            />
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setInterviewTargetApp(null)}
                className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs font-semibold text-zinc-300"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-4 py-1.5 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400"
              >
                Confirm Schedule
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
