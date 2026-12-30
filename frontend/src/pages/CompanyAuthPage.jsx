import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Building2, FileCheck2, Upload } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

function parseCsvList(value) {
  return value
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function CompanyAuthPage({ initialMode = "login" }) {
  const [mode, setMode] = useState(initialMode);
  const navigate = useNavigate();
  const { applyAuthResponse } = useAuth();

  // Account info
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [description, setDescription] = useState("");
  const [isStartup, setIsStartup] = useState(false);

  // 9-field Company Assessment Quiz
  const [companyName, setCompanyName] = useState("");
  const [industry, setIndustry] = useState("");
  const [companySize, setCompanySize] = useState("11-50");
  const [website, setWebsite] = useState("");
  const [registrationInfo, setRegistrationInfo] = useState("");
  const [availablePositions, setAvailablePositions] = useState("");
  const [requiredSkills, setRequiredSkills] = useState("");
  const [vacancyCount, setVacancyCount] = useState("2");
  const [salaryOfferedRange, setSalaryOfferedRange] = useState("");

  // Verification Document Upload
  const [documentType, setDocumentType] = useState("Incorporation Certificate");
  const [expiryDate, setExpiryDate] = useState("");
  const [docFile, setDocFile] = useState(null);
  const [uploadedFileUrl, setUploadedFileUrl] = useState("");
  const [uploadingDoc, setUploadingDoc] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleUploadDoc = async (file) => {
    if (!file) return;
    setDocFile(file);
    setUploadingDoc(true);
    setError("");
    try {
      const res = await api.uploadVerificationDocument(file);
      setUploadedFileUrl(res.file_url);
    } catch (err) {
      setError(err.message);
      setUploadedFileUrl("");
    } finally {
      setUploadingDoc(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      if (mode === "login") {
        const res = await api.loginAdministration({ email, password });
        applyAuthResponse(res);
      } else {
        if (!uploadedFileUrl) {
          throw new Error(
            "Please upload a verification document (PDF, PNG, or JPG) before registering."
          );
        }
        const res = await api.registerAdministration({
          name,
          email,
          password,
          description: description.trim() || null,
          is_startup: isStartup,
          quiz: {
            company_name: companyName,
            industry,
            company_size: companySize,
            website,
            registration_info: registrationInfo,
            available_positions: parseCsvList(availablePositions),
            required_skills: parseCsvList(requiredSkills),
            vacancy_count: Number(vacancyCount) || 1,
            salary_offered_range: salaryOfferedRange,
          },
          documents: [
            {
              document_type: documentType,
              file_url: uploadedFileUrl,
              expiry_date: expiryDate || null,
            },
          ],
        });
        applyAuthResponse(res);
      }
      navigate("/company", { replace: true });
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
                <Building2 className="h-5 w-5" />
              </div>
              <div>
                <h1 className="text-lg font-bold">
                  {mode === "login"
                    ? "Employer (Administration) Sign In"
                    : "Company Registration & 9-Field Assessment Quiz"}
                </h1>
                <p className="text-xs text-pink-200/80">
                  Verified Hiring · Blue Tick / Yellow Tick · Applicant Pipeline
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
                    Representative / Hiring Contact Name *
                  </label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Acme Talent Team"
                    className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-zinc-300">
                  Work Email *
                </label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="hr@company.com"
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
                <div className="rounded-xl border border-zinc-800 bg-zinc-950/70 p-5">
                  <h2 className="text-sm font-bold text-white">
                    Mandatory 9-Field Company Assessment Quiz (FR-08)
                  </h2>
                  <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        1. Legal Company Name *
                      </label>
                      <input
                        type="text"
                        required
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                        placeholder="Acme Cloud Corp"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        2. Industry *
                      </label>
                      <input
                        type="text"
                        required
                        value={industry}
                        onChange={(e) => setIndustry(e.target.value)}
                        placeholder="Cloud Software"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        3. Company Size *
                      </label>
                      <select
                        value={companySize}
                        onChange={(e) => setCompanySize(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                      >
                        <option value="1-10">1-10</option>
                        <option value="11-50">11-50</option>
                        <option value="51-200">51-200</option>
                        <option value="201-500">201-500</option>
                        <option value="500+">500+</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        4. Official Website *
                      </label>
                      <input
                        type="text"
                        required
                        value={website}
                        onChange={(e) => setWebsite(e.target.value)}
                        placeholder="https://acmecorp.com"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        5. Registration Info / CIN / Tax ID *
                      </label>
                      <input
                        type="text"
                        required
                        value={registrationInfo}
                        onChange={(e) => setRegistrationInfo(e.target.value)}
                        placeholder="CIN-U72900KA2022PTC123456"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        6. Available Positions * (comma-separated)
                      </label>
                      <input
                        type="text"
                        required
                        value={availablePositions}
                        onChange={(e) => setAvailablePositions(e.target.value)}
                        placeholder="Backend Engineer, Product Designer"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        7. Required Skills * (comma-separated)
                      </label>
                      <input
                        type="text"
                        required
                        value={requiredSkills}
                        onChange={(e) => setRequiredSkills(e.target.value)}
                        placeholder="Python, FastAPI, PostgreSQL"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        8. Total Vacancy Count *
                      </label>
                      <input
                        type="number"
                        min="1"
                        required
                        value={vacancyCount}
                        onChange={(e) => setVacancyCount(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white focus:border-pink-500 focus:outline-none"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="block text-xs font-semibold text-zinc-300">
                        9. Salary Offered Range *
                      </label>
                      <input
                        type="text"
                        required
                        value={salaryOfferedRange}
                        onChange={(e) => setSalaryOfferedRange(e.target.value)}
                        placeholder="15-24 LPA or $110k-$150k"
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <div className="sm:col-span-2">
                      <label className="block text-xs font-semibold text-zinc-300">
                        Company Description
                      </label>
                      <textarea
                        rows={2}
                        value={description}
                        onChange={(e) => setDescription(e.target.value)}
                        placeholder="Briefly describe your company mission and engineering culture..."
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white placeholder-zinc-500 focus:border-pink-500 focus:outline-none"
                      />
                    </div>

                    <label className="flex items-center gap-2 text-xs font-semibold text-zinc-300 sm:col-span-2">
                      <input
                        type="checkbox"
                        checked={isStartup}
                        onChange={(e) => setIsStartup(e.target.checked)}
                        className="h-4 w-4 rounded border-zinc-700 bg-zinc-900 text-pink-500 accent-pink-500"
                      />
                      We are a registered startup (eligible for Yellow Tick verification)
                    </label>
                  </div>
                </div>

                {/* Verification Document Upload */}
                <div className="rounded-xl border border-pink-500/30 bg-pink-950/20 p-5">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-white">
                    <FileCheck2 className="h-4 w-4 text-pink-400" />
                    Business Verification Document (FR-09)
                  </h3>
                  <p className="mt-1 text-xs text-zinc-400">
                    Licenses with less than 18 months validity are automatically flagged for Admin review before Blue Tick / Yellow Tick badge issuance.
                  </p>

                  <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        Document Type *
                      </label>
                      <input
                        type="text"
                        required
                        value={documentType}
                        onChange={(e) => setDocumentType(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-zinc-300">
                        License Expiry Date (if applicable)
                      </label>
                      <input
                        type="date"
                        value={expiryDate}
                        onChange={(e) => setExpiryDate(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-white"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-pink-500/40 bg-zinc-950 px-4 py-4 text-xs font-semibold text-pink-300 hover:border-pink-400">
                        <Upload className="h-4 w-4 text-pink-400" />
                        {uploadingDoc
                          ? "Uploading document..."
                          : uploadedFileUrl
                          ? `Uploaded: ${docFile?.name || uploadedFileUrl}`
                          : "Click to upload Incorporation Certificate / Tax License (PDF, PNG, JPG)"}
                        <input
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg"
                          className="hidden"
                          onChange={(e) => handleUploadDoc(e.target.files?.[0])}
                        />
                      </label>
                    </div>
                  </div>
                </div>
              </>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <p className="text-xs text-zinc-400">
                Looking for a job?{" "}
                <Link
                  to="/login/employee"
                  className="font-semibold text-pink-400 hover:underline"
                >
                  Switch to Employee Portal
                </Link>
              </p>
              <button
                type="submit"
                disabled={submitting || uploadingDoc}
                className="rounded-xl bg-gradient-to-r from-pink-600 to-rose-500 px-6 py-2.5 text-sm font-bold text-white shadow-sm hover:from-pink-500 hover:to-rose-400 disabled:opacity-50"
              >
                {submitting
                  ? "Submitting..."
                  : mode === "login"
                  ? "Sign In to Company Workspace"
                  : "Submit Company Quiz & Documents"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
