# Project Rules: agentDOOM (Job Portal & Professional Networking Website)

## 1. Tech Stack & Architecture
- **Backend:** Python (FastAPI) with SQLAlchemy ORM and Pydantic v2 validation[cite: 7].
- **Database:** PostgreSQL (SQLite fallback for local dev) strictly following the schema in `models.py`[cite: 7, 25, 26, 27].
- **Frontend:** Responsive React + Tailwind CSS (Naukri.com job-discovery density + LinkedIn networking feed)[cite: 7, 24].
- **AI Engine:** Official `google-genai` Python SDK (`gemini-2.5-flash`) using `GEMINI_API_KEY` from `.env` with structured JSON outputs[cite: 7, 9, 17].
- **Security:** Adaptive password hashing (`bcrypt`/`argon2`), JWT authentication with Role-Based Access Control (RBAC), and strict route guards[cite: 24].

## 2. Non-Negotiable Business Rules (From SRS v2.0)
1. **Three Account Roles (`BR-01`, `FR-01` to `FR-03`):**
   - `Employee` (Job Seekers)
   - `Administration` (Companies / Employers)
   - `Admin` (Website Management Team — **MUST remain 100% hidden** from public search, feeds, directory listings, and connection suggestions; restricted to `/internal-admin-portal`)[cite: 5, 11, 24, 28].
2. **Quiz-Gated Onboarding (`BR-02`, `FR-07` to `FR-10`):**
   - Separate registration/login UIs for `Employee` and `Administration`[cite: 11, 28].
   - `Employee` registration requires completing the 8-field Employee Assessment Quiz[cite: 12].
   - `Administration` registration requires completing the 9-field Company Assessment Quiz and uploading verification documents (flagging license validity < 18 months for Admin review)[cite: 12, 13, 27].
3. **Verification Badges (`BR-03`, `BR-04`, `FR-11` to `FR-15`):**
   - Badge values: `None`, `Yellow_Tick` (genuine new companies/startups), `Blue_Tick` (highly verified established companies)[cite: 14, 25, 28].
   - ONLY `Admin` accounts can assign or revoke badges[cite: 14, 28]. Normal users/companies cannot self-assign[cite: 14].
4. **Asymmetric Connection Permission Model (`BR-05`, `FR-29` to `FR-33`):**
   - `Employee` -> can connect with `Employee` AND connect/follow `Administration`[cite: 19, 28].
   - `Administration` -> can connect/follow `Administration` ONLY[cite: 19, 28].
   - **STRICT BLOCK:** `Administration` accounts MUST NEVER be allowed to follow or connect with `Employee` accounts. Enforce this at both the UI layer and API dependency layer (return `HTTP 403 Forbidden`)[cite: 19, 28].
5. **Job & 6-State Application Pipeline (`BR-06`, `BR-07`, `FR-16` to `FR-28`):**
   - Closed jobs (`status == "Closed"`) immediately reject new applications[cite: 15, 28].
   - Application statuses must strictly follow: `Applied`, `Under Review`, `Shortlisted`, `Interview Scheduled`, `Selected`, `Rejected`[cite: 18, 28].
   - Employees can withdraw active applications (`is_withdrawn = True`)[cite: 18, 28].
6. **Messaging & Engagement (`BR-08`, `FR-34` to `FR-43`):**
   - Direct messaging allowed between `Employee <-> Employee`, `Employee <-> Administration`, and `Administration <-> Administration` with real-time unread badge counters[cite: 21, 28].
   - Daily activity increments `activity_streak`; maintain `Profile_Completion_Score` (0–100%) on all Employee profiles[cite: 11, 22, 25].

## 3. Coding & QA Standards
- Never hardcode API keys; always load `GEMINI_API_KEY` via `os.getenv`[cite: 7].
- Every API endpoint must validate role permissions via FastAPI `Depends(require_role(...))`[cite: 24].
- After building any module, run automated verification tests in Antigravity's browser/terminal to verify acceptance criteria before moving on.