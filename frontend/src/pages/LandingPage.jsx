import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Briefcase,
  Building2,
  CheckCircle2,
  MapPin,
  Search,
  Sparkles,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import { BadgePill } from "../components/BadgePill";

export function LandingPage() {
  const [jobs, setJobs] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [searchQ, setSearchQ] = useState("");
  const [locationQ, setLocationQ] = useState("");
  const [jobTypeQ, setJobTypeQ] = useState("");
  const [loading, setLoading] = useState(true);

  const loadDiscovery = async (q = "", location = "", jobType = "") => {
    setLoading(true);
    try {
      const [jobRows, compRows] = await Promise.all([
        api.searchJobs({ q, location, job_type: jobType, limit: 8 }),
        api.listCompanies({ limit: 6 }),
      ]);
      setJobs(jobRows || []);
      setCompanies(compRows || []);
    } catch (_err) {
      // Backend might be offline during static preview
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDiscovery();
  }, []);

  const handleSearch = (e) => {
    e.preventDefault();
    loadDiscovery(searchQ, locationQ, jobTypeQ);
  };

  return (
    <div className="min-h-screen bg-neutral-950 text-zinc-100">
      {/* Public Navbar (Admin portal strictly hidden) */}
      <header className="border-b border-zinc-800 bg-black/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-pink-600 to-rose-500 text-white shadow-sm shadow-pink-950/60">
              <Briefcase className="h-5 w-5" />
            </div>
            <div>
              <span className="bg-gradient-to-r from-white via-pink-200 to-pink-400 bg-clip-text text-lg font-extrabold tracking-tight text-transparent">
                agentDOOM
              </span>
              <span className="ml-2 rounded-full bg-pink-500/15 px-2 py-0.5 text-[11px] font-semibold text-pink-300 ring-1 ring-inset ring-pink-500/30">
                AI Career Network
              </span>
            </div>
          </Link>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link
              to="/login/employee"
              className="rounded-lg border border-zinc-700 bg-zinc-900 px-3.5 py-2 text-xs font-semibold text-zinc-200 hover:border-pink-500/50 hover:text-pink-300"
            >
              Employee Login
            </Link>
            <Link
              to="/register/employee"
              className="rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:from-pink-500 hover:to-rose-400"
            >
              Join as Job Seeker
            </Link>
            <span className="hidden sm:inline text-zinc-700">|</span>
            <Link
              to="/login/company"
              className="rounded-lg border border-zinc-700 bg-zinc-900 px-3.5 py-2 text-xs font-semibold text-zinc-200 hover:border-pink-500/50 hover:text-pink-300"
            >
              Employer Login
            </Link>
            <Link
              to="/register/company"
              className="rounded-lg border border-pink-500/40 bg-pink-500/15 px-3.5 py-2 text-xs font-semibold text-pink-300 hover:bg-pink-500/25"
            >
              Hire Talent
            </Link>
          </div>
        </div>
      </header>

      {/* Hero + Naukri-style High-Density Job Search */}
      <section className="border-b border-zinc-800 bg-gradient-to-br from-black via-neutral-950 to-pink-950/50 text-white">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6">
          <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-1.5 rounded-full border border-pink-500/30 bg-pink-500/10 px-3 py-1 text-xs font-semibold text-pink-300 backdrop-blur">
                <Sparkles className="h-3.5 w-3.5 text-pink-400" />
                Powered by Gemini AI Resume Parsing & Match Scoring
              </div>
              <h1 className="mt-4 text-3xl font-extrabold tracking-tight sm:text-5xl">
                High-precision job discovery meets{" "}
                <span className="bg-gradient-to-r from-pink-400 to-rose-400 bg-clip-text text-transparent">
                  verified professional networking.
                </span>
              </h1>
              <p className="mt-4 max-w-2xl text-sm leading-relaxed text-zinc-300 sm:text-base">
                Complete your role-tailored Assessment Quiz, unlock personalized AI job matches with missing-skill roadmaps, and connect directly with Blue Tick & Yellow Tick verified employers.
              </p>

              {/* Naukri-density Search Bar */}
              <form
                onSubmit={handleSearch}
                className="mt-7 grid grid-cols-1 gap-2 rounded-2xl border border-zinc-800 bg-zinc-900/95 p-2.5 text-zinc-100 shadow-2xl shadow-black/80 sm:grid-cols-12"
              >
                <div className="flex items-center gap-2 rounded-xl px-3 py-2 sm:col-span-5">
                  <Search className="h-4 w-4 shrink-0 text-pink-400" />
                  <input
                    type="text"
                    value={searchQ}
                    onChange={(e) => setSearchQ(e.target.value)}
                    placeholder="Role, skill, or company..."
                    className="w-full bg-transparent text-sm text-white placeholder-zinc-500 focus:outline-none"
                  />
                </div>
                <div className="flex items-center gap-2 border-t border-zinc-800 px-3 py-2 sm:col-span-3 sm:border-l sm:border-t-0">
                  <MapPin className="h-4 w-4 shrink-0 text-pink-400" />
                  <input
                    type="text"
                    value={locationQ}
                    onChange={(e) => setLocationQ(e.target.value)}
                    placeholder="Location"
                    className="w-full bg-transparent text-sm text-white placeholder-zinc-500 focus:outline-none"
                  />
                </div>
                <div className="border-t border-zinc-800 px-2 py-1 sm:col-span-2 sm:border-l sm:border-t-0">
                  <select
                    value={jobTypeQ}
                    onChange={(e) => setJobTypeQ(e.target.value)}
                    className="h-full w-full bg-zinc-900 text-xs font-medium text-zinc-200 focus:outline-none"
                  >
                    <option value="">All Types</option>
                    <option value="Full-Time">Full-Time</option>
                    <option value="Part-Time">Part-Time</option>
                    <option value="Internship">Internship</option>
                  </select>
                </div>
                <button
                  type="submit"
                  className="rounded-xl bg-gradient-to-r from-pink-600 to-rose-500 px-4 py-2.5 text-xs font-bold text-white hover:from-pink-500 hover:to-rose-400 sm:col-span-2"
                >
                  Search Jobs
                </button>
              </form>
            </div>

            {/* Dual Onboarding Cards */}
            <div className="space-y-4 lg:col-span-5">
              <div className="rounded-2xl border border-zinc-800 bg-zinc-900 p-5 text-zinc-100 shadow-xl shadow-black/60">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-pink-400">
                    <Users className="h-4 w-4" /> For Job Seekers
                  </span>
                  <span className="rounded bg-pink-500/15 px-2 py-0.5 text-[11px] font-semibold text-pink-300 ring-1 ring-inset ring-pink-500/30">
                    8-Field Quiz
                  </span>
                </div>
                <h2 className="mt-2 text-lg font-bold text-white">Employee Workspace</h2>
                <ul className="mt-2 space-y-1.5 text-xs text-zinc-300">
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5 text-pink-400" />
                    PDF Resume AI Auto-Fill & Profile Completion Score
                  </li>
                  <li className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5 text-pink-400" />
                    6-Stage Application Tracker & Daily AI Skill Challenges
                  </li>
                </ul>
                <div className="mt-4 flex gap-2">
                  <Link
                    to="/register/employee"
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-gradient-to-r from-pink-600 to-rose-500 px-3 py-2 text-xs font-semibold text-white hover:from-pink-500 hover:to-rose-400"
                  >
                    Register & Take Quiz <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Link
                    to="/login/employee"
                    className="rounded-lg border border-zinc-700 px-3 py-2 text-xs font-semibold text-zinc-200 hover:border-pink-500/40 hover:text-pink-300"
                  >
                    Login
                  </Link>
                </div>
              </div>

              <div className="rounded-2xl border border-pink-500/30 bg-gradient-to-br from-black to-pink-950/40 p-5 text-white shadow-xl">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-pink-300">
                    <Building2 className="h-4 w-4" /> For Companies
                  </span>
                  <span className="rounded bg-pink-500/20 px-2 py-0.5 text-[11px] font-semibold text-pink-200">
                    9-Field Quiz + Docs
                  </span>
                </div>
                <h2 className="mt-2 text-lg font-bold">Administration Workspace</h2>
                <p className="mt-1 text-xs text-zinc-300">
                  Earn Blue Tick or Yellow Tick verification badges, manage open/closed job pipelines, and review applicants with Quiz insights.
                </p>
                <div className="mt-4 flex gap-2">
                  <Link
                    to="/register/company"
                    className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-white px-3 py-2 text-xs font-semibold text-black hover:bg-pink-100"
                  >
                    Register Company <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                  <Link
                    to="/login/company"
                    className="rounded-lg border border-pink-400/30 px-3 py-2 text-xs font-semibold text-pink-200 hover:bg-pink-500/15"
                  >
                    Login
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Live Open Jobs & Verified Companies Preview */}
      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-8 px-4 py-10 sm:px-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-white">
              Live Open Positions
            </h2>
            <span className="text-xs text-zinc-400">
              {jobs.length} results shown
            </span>
          </div>

          {loading ? (
            <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
              Loading live jobs...
            </div>
          ) : jobs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-8 text-center text-xs text-zinc-400">
              No open jobs match your search yet. Register as a Company to post openings or adjust filters.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {jobs.map((job) => (
                <div
                  key={job.job_id}
                  className="flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm hover:border-pink-500/40"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="text-sm font-bold text-white">
                          {job.title}
                        </h3>
                        <p className="text-xs font-medium text-zinc-400">
                          {job.company?.company_name || "Verified Employer"}
                        </p>
                      </div>
                      {job.company?.badge_type &&
                        job.company.badge_type !== "None" && (
                          <BadgePill badgeType={job.company.badge_type} />
                        )}
                    </div>

                    <div className="mt-2.5 flex flex-wrap gap-2 text-[11px] text-zinc-300">
                      <span className="rounded bg-zinc-800 px-2 py-0.5">
                        {job.job_type}
                      </span>
                      {job.location && (
                        <span className="rounded bg-zinc-800 px-2 py-0.5">
                          {job.location}
                        </span>
                      )}
                      {(job.salary_min || job.salary_max) && (
                        <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-medium text-emerald-300">
                          {job.salary_min ?? 0} – {job.salary_max ?? "Open"}
                        </span>
                      )}
                    </div>

                    <div className="mt-3 flex flex-wrap gap-1">
                      {(job.required_skills || []).slice(0, 4).map((skill) => (
                        <span
                          key={skill}
                          className="rounded-full bg-pink-500/15 px-2 py-0.5 text-[11px] font-medium text-pink-300"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-zinc-800 pt-3">
                    <span className="text-[11px] text-zinc-500">
                      {job.vacancies} opening(s)
                    </span>
                    <Link
                      to="/login/employee"
                      className="text-xs font-semibold text-pink-400 hover:text-pink-300"
                    >
                      Sign in to Apply →
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Verified Companies Sidebar */}
        <aside className="space-y-4 lg:col-span-4">
          <h2 className="text-lg font-bold text-white">
            Featured Employers
          </h2>
          <div className="space-y-3">
            {companies.length === 0 ? (
              <div className="rounded-xl border border-dashed border-zinc-700 bg-zinc-900 p-6 text-center text-xs text-zinc-400">
                Registered employers will appear here.
              </div>
            ) : (
              companies.map((comp) => (
                <div
                  key={comp.company_id}
                  className="rounded-xl border border-zinc-800 bg-zinc-900 p-4 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-bold text-white">
                        {comp.company_name}
                      </h3>
                      <p className="text-xs text-zinc-400">
                        {comp.industry || "Technology"} · {comp.company_size || "Growing"}
                      </p>
                    </div>
                    <BadgePill
                      badgeType={comp.badge_type}
                      verificationStatus={comp.verification_status}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}
