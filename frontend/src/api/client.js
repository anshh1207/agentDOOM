const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const TOKEN_STORAGE_KEY = "agentdoom_token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function buildMediaUrl(path) {
  if (!path) return "";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  return `${API_BASE}${path}`;
}

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

function buildQuery(params = {}) {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && val !== "") {
      sp.append(key, String(val));
    }
  });
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

async function request(path, options = {}) {
  const { method = "GET", body, isFormData = false, token } = options;
  const authToken = token ?? getStoredToken();
  const headers = {};

  if (!isFormData && body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : isFormData ? body : JSON.stringify(body),
  });

  const contentType = res.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    data = await res.json();
  } else {
    const text = await res.text();
    data = text ? { detail: text } : null;
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (data?.detail) {
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail)) {
        message = data.detail
          .map((err) => `${(err.loc || []).slice(-1)[0] || "field"}: ${err.msg}`)
          .join("; ");
      }
    }
    throw new ApiError(message, res.status, data);
  }

  return data;
}

export const api = {
  // --- Auth & Onboarding ---
  registerEmployee: (payload) =>
    request("/api/auth/register/employee", { method: "POST", body: payload }),
  registerAdministration: (payload) =>
    request("/api/auth/register/administration", { method: "POST", body: payload }),
  loginEmployee: (payload) =>
    request("/api/auth/login/employee", { method: "POST", body: payload }),
  loginAdministration: (payload) =>
    request("/api/auth/login/administration", { method: "POST", body: payload }),
  getMe: (token) => request("/api/auth/me", { token }),
  logout: () => request("/api/auth/logout", { method: "POST" }),

  // --- Uploads ---
  uploadVerificationDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/uploads/documents", {
      method: "POST",
      body: form,
      isFormData: true,
    });
  },
  uploadAndParseResume: (file, overwriteExisting = false) => {
    const form = new FormData();
    form.append("file", file);
    return request(
      `/api/uploads/resume${buildQuery({ overwrite_existing: overwriteExisting })}`,
      {
        method: "POST",
        body: form,
        isFormData: true,
      }
    );
  },

  // --- Employees & Companies ---
  getMyEmployeeProfile: () => request("/api/employees/me"),
  updateMyEmployeeProfile: (payload) =>
    request("/api/employees/me", { method: "PUT", body: payload }),
  listEmployees: (params) => request(`/api/employees${buildQuery(params)}`),
  getMyCompanyProfile: () => request("/api/companies/me"),
  updateMyCompanyProfile: (payload) =>
    request("/api/companies/me", { method: "PUT", body: payload }),
  uploadCompanyDocument: (file, documentType, expiryDate) => {
    const form = new FormData();
    form.append("file", file);
    form.append("document_type", documentType);
    if (expiryDate) form.append("expiry_date", expiryDate);
    return request("/api/companies/me/documents", {
      method: "POST",
      body: form,
      isFormData: true,
    });
  },
  listCompanies: (params) => request(`/api/companies${buildQuery(params)}`),
  searchDirectory: (q) => request(`/api/directory/search${buildQuery({ q })}`),

  // --- Jobs & AI Recommendations ---
  searchJobs: (params) => request(`/api/jobs${buildQuery(params)}`),
  getJobRecommendations: (params) =>
    request(`/api/jobs/recommendations${buildQuery(params)}`),
  getMyCompanyJobs: (params) => request(`/api/jobs/me${buildQuery(params)}`),
  createJob: (payload) => request("/api/jobs", { method: "POST", body: payload }),
  updateJob: (jobId, payload) =>
    request(`/api/jobs/${jobId}`, { method: "PUT", body: payload }),
  updateJobStatus: (jobId, status) =>
    request(`/api/jobs/${jobId}/status`, {
      method: "PATCH",
      body: { status },
    }),
  deleteJob: (jobId) => request(`/api/jobs/${jobId}`, { method: "DELETE" }),
  getJobDetail: (jobId) => request(`/api/jobs/${jobId}`),
  getSavedJobs: () => request("/api/jobs/saved"),
  saveJob: (jobId) => request(`/api/jobs/${jobId}/save`, { method: "POST" }),
  unsaveJob: (jobId) => request(`/api/jobs/${jobId}/save`, { method: "DELETE" }),

  // --- Applications (6-State Workflow) ---
  applyToJob: (payload) =>
    request("/api/applications", { method: "POST", body: payload }),
  getMyApplications: (params) =>
    request(`/api/applications/me${buildQuery(params)}`),
  getJobApplications: (jobId, params) =>
    request(`/api/applications/job/${jobId}${buildQuery(params)}`),
  updateApplicationStatus: (applicationId, payload) =>
    request(`/api/applications/${applicationId}/status`, {
      method: "PATCH",
      body: payload,
    }),
  withdrawApplication: (applicationId) =>
    request(`/api/applications/${applicationId}/withdraw`, { method: "PATCH" }),

  // --- Networking (BR-05 Asymmetric Model) ---
  sendConnectionOrFollow: (payload) =>
    request("/api/networking/connections", { method: "POST", body: payload }),
  followCompany: (receiverId) =>
    request(`/api/networking/follow/${receiverId}`, { method: "POST" }),
  respondConnection: (connectionId, status) =>
    request(`/api/networking/connections/${connectionId}/respond`, {
      method: "PATCH",
      body: { status },
    }),
  removeConnection: (connectionId) =>
    request(`/api/networking/connections/${connectionId}`, { method: "DELETE" }),
  listConnections: (params) =>
    request(`/api/networking/connections${buildQuery(params)}`),
  getConnectionSuggestions: (limit = 20) =>
    request(`/api/networking/suggestions${buildQuery({ limit })}`),
  getNetworkingStats: () => request("/api/networking/stats"),

  // --- Messaging ---
  sendMessage: (payload) =>
    request("/api/messages", { method: "POST", body: payload }),
  getUnreadMessageCount: () => request("/api/messages/unread-count"),
  listConversations: () => request("/api/messages/conversations"),
  openMessageThread: (partnerId) =>
    request(`/api/messages/threads/${partnerId}`),

  // --- Engagement, Feed, Challenges & Notifications ---
  getDailyJobFeed: (limit = 10) =>
    request(`/api/engagement/job-feed${buildQuery({ limit })}`),
  getTrendingJobs: (limit = 10) =>
    request(`/api/engagement/trending-jobs${buildQuery({ limit })}`),
  listPosts: (params) => request(`/api/engagement/posts${buildQuery(params)}`),
  listSavedPosts: () => request("/api/engagement/posts/saved"),
  createPost: (payload) =>
    request("/api/engagement/posts", { method: "POST", body: payload }),
  updatePost: (postId, payload) =>
    request(`/api/engagement/posts/${postId}`, { method: "PATCH", body: payload }),
  deletePost: (postId) =>
    request(`/api/engagement/posts/${postId}`, { method: "DELETE" }),
  savePost: (postId) =>
    request(`/api/engagement/posts/${postId}/save`, { method: "POST" }),
  unsavePost: (postId) =>
    request(`/api/engagement/posts/${postId}/save`, { method: "DELETE" }),
  getDailyChallenge: () => request("/api/engagement/daily-challenge"),
  generateDailyChallenge: () =>
    request("/api/engagement/daily-challenge/generate", { method: "POST" }),
  submitDailyChallenge: (challengeId, selectedAnswer) =>
    request(`/api/engagement/daily-challenge/${challengeId}/submit`, {
      method: "POST",
      body: { selected_answer: selectedAnswer },
    }),
  getSkillImprovement: () => request("/api/engagement/skill-improvement"),
  listNotifications: (params) =>
    request(`/api/engagement/notifications${buildQuery(params)}`),
  markNotificationRead: (notificationId) =>
    request(`/api/engagement/notifications/${notificationId}/read`, {
      method: "PATCH",
    }),
  markAllNotificationsRead: () =>
    request("/api/engagement/notifications/read-all", { method: "PATCH" }),
  reportUser: (payload) =>
    request("/api/engagement/reports", { method: "POST", body: payload }),

  // --- Hidden Internal Admin Portal ---
  adminLogin: (payload) =>
    request("/api/internal-admin-portal/login", { method: "POST", body: payload }),
  adminAnalytics: () => request("/api/internal-admin-portal/analytics"),
  adminListCompanies: (params) =>
    request(`/api/internal-admin-portal/companies${buildQuery(params)}`),
  adminListFlaggedCompanies: () =>
    request("/api/internal-admin-portal/companies/flagged"),
  adminAiPrescreenDocument: (companyId, documentId) =>
    request(
      `/api/internal-admin-portal/companies/${companyId}/documents/${documentId}/ai-prescreen`,
      { method: "POST" }
    ),
  adminVerifyCompany: (companyId, payload) =>
    request(`/api/internal-admin-portal/companies/${companyId}/verification`, {
      method: "PATCH",
      body: payload,
    }),
  adminListReports: (params) =>
    request(`/api/internal-admin-portal/reports${buildQuery(params)}`),
  adminHandleReport: (reportId, payload) =>
    request(`/api/internal-admin-portal/reports/${reportId}`, {
      method: "PATCH",
      body: payload,
    }),
  adminListUsers: (params) =>
    request(`/api/internal-admin-portal/users${buildQuery(params)}`),
  adminUpdateUserStatus: (userId, accountStatus) =>
    request(`/api/internal-admin-portal/users/${userId}/status`, {
      method: "PATCH",
      body: { account_status: accountStatus },
    }),
};
