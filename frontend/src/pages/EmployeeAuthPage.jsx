import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Briefcase, Sparkles } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

function parseCsvList(value) {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function EmployeeAuthPage({ initialMode = "login" }) {
  const [mode, setMode] = useState(initialMode);
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();

  // Credentials & profile
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [headline, setHeadline] = useState("");
  const [location, setLocation] = useState("");

  // 8-field Employee Assessment Quiz
  const [qualifications, setQualifications] = useState("");
  const [skillsText, setSkillsText] = useState("");
  const [certificationsText, setCertificationsText] = useState("");
  const [workExperienceYears, setWorkExperienceYears] = useState("1");
  const [interestsText, setInterestsText] = useState("");
  const [preferredRole, setPreferredRole] = useState("");
  const [expectedSalary, setExpectedSalary] = useState("80000");
  const [preferredLocation, setPreferredLocation] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      if (mode === "login") {
        const res = await api.loginEmployee({ email, password });
        applyAuthResponse(res);
      } else {
        const res = await api.registerEmployee({
          name,
          email,
          password,
          headline: headline.trim() || null,
          location: location.trim() || null,
          quiz: {
            qualifications,
            tech_nontech_skills: parseCsvList(skillsText),
            certifications: parseCsvList(certificationsText),
            work_experience_years: Number(workExperienceYears) || 0,
            areas_of_interest: parseCsvList(interestsText),
            preferred_role: preferredRole,
            expected_salary: Number(expectedSalary),
            preferred_location: preferredLocation,
          },
        });
        applyAuthResponse(res);
      }
      navigate("/employee", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-black via-neutral-950 to-pink-950/30 px-4 py-8 text-zinc-100 sm:px-6">
      <div className="mx-auto max-w-3xl">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-pink-400 hover:text-pink-300"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to agentDOOM Home
        </Link>

        <div className="mt-4 overflow-hidden rounded-2xl border border-zinc-800 bg-zinc-900 shadow-2xl">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 bg-gradient-to-r from-black via-zinc-950 to-pink-950 px-6 py-5 text-white">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pink-500/20 text-pink-400 ring-1 ring-pink-500/30">
                <Briefcase className="h-5 w-5" />
              </div>
              <div>
                <h1 className="text-lg font-bold">
                  {mode === "login"
                    ? "Employee Portal Sign In"
                    : "Employee Registration & 8-Field Assessment Quiz"}
                </h1>
                <p className="text-xs text-pink-200/80">
                  Job Seekers · AI Job Matching · Career Network
                </p>
              </div>
            </div>

            <div className="flex rounded-lg border border-zinc-800 bg-black/50 p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError("");
                }}
                className={`rounded-md px-3 py-1.5 ${
                  mode === "login"
                    ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white"
                    : "text-zinc-300"
                }`}
              >
                Login
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError("");
                }}
                className={`rounded-md px-3 py-1.5 ${
                  mode === "register"
                    ? "bg-gradient-to-r from-pink-600 to-rose-500 text-white"
                    : "text-zinc-300"
                }`}
              >
                Register
              </button>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6 p-6">
            {error && (
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/15 px-4 py-3 text-xs font-medium text-rose-300">
                {error}
              </div>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {mode === "register" && (
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-zinc-300">
                    Full Name *
                  </label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g., Jane Doe"
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-zinc-300">
                  Email Address *
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="jane@example.com"
                  className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">
                  Password * (min 8 chars)
                </label>
                <input
                  type="password"
                  required
                  minLength={mode === "register" ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                />
              </div>
            </div>

            {mode === "register" && (
              <>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-semibold text-zinc-300">
                      Headline (Optional, +10% Score)
                    </label>
                    <input
                      type="text"
                      value={headline}
                      onChange={(e) => setHeadline(e.target.value)}
                      placeholder="Full Stack Python Engineer"
                      className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-zinc-300">
                      Current Location (Optional, +10% Score)
                    </label>
                    <input
                      type="text"
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                      placeholder="Bengaluru, India"
                      className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="rounded-xl border border-pink-500/30 bg-pink-950/20 p-5">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-pink-400" />
                    <h2 className="text-sm font-bold text-white">
                      Mandatory 8-Field Employee Assessment Quiz (FR-07)
                    </h2>
                  </div>
                  <p className="mt-1 text-xs text-zinc-400">
                    Used to calculate your initial Profile Completion Score and power Gemini AI job matching.
                  </p>

                  <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        1. Highest Qualifications *
                      </label>
                      <input
                        type="text"
                        required
                        value={qualifications}
                        onChange={(e) => setQualifications(e.target.value)}
                        placeholder="B.Tech Computer Science"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        2. Tech & Non-Tech Skills * (comma-separated)
                      </label>
                      <input
                        type="text"
                        required
                        value={skillsText}
                        onChange={(e) => setSkillsText(e.target.value)}
                        placeholder="Python, FastAPI, React, SQL"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        3. Certifications (comma-separated)
                      </label>
                      <input
                        type="text"
                        value={certificationsText}
                        onChange={(e) => setCertificationsText(e.target.value)}
                        placeholder="AWS Developer, Google Cloud"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        4. Work Experience (Years) *
                      </label>
                      <input
                        type="number"
                        step="0.5"
                        min="0"
                        max="80"
                        required
                        value={workExperienceYears}
                        onChange={(e) => setWorkExperienceYears(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        5. Areas of Interest * (comma-separated)
                      </label>
                      <input
                        type="text"
                        required
                        value={interestsText}
                        onChange={(e) => setInterestsText(e.target.value)}
                        placeholder="Backend Systems, AI Engineering"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        6. Preferred Role *
                      </label>
                      <input
                        type="text"
                        required
                        value={preferredRole}
                        onChange={(e) => setPreferredRole(e.target.value)}
                        placeholder="Backend Engineer"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        7. Expected Annual Salary *
                      </label>
                      <input
                        type="number"
                        min="1"
                        required
                        value={expectedSalary}
                        onChange={(e) => setExpectedSalary(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        8. Preferred Location *
                      </label>
                      <input
                        type="text"
                        required
                        value={preferredLocation}
                        onChange={(e) => setPreferredLocation(e.target.value)}
                        placeholder="Bengaluru / Remote"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                  </div>
                </div>
              </>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <p className="text-xs text-zinc-400">
                Hiring for a company?{" "}
                <Link
                  to="/login/company"
                  className="font-semibold text-pink-400 hover:underline"
                >
                  Switch to Employer Portal
                </Link>
              </p>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-xl bg-gradient-to-r from-pink-600 to-rose-500 px-6 py-2.5 text-sm font-bold text-white shadow-sm hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
              >
                {submitting
                  ? "Submitting..."
                  : mode === "login"
                  ? "Sign In to Employee Workspace"
                  : "Complete Quiz & Create Account"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
