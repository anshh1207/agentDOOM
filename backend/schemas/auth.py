"""Pydantic v2 schemas for Authentication, Registration, RBAC, and Admin portal."""

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from backend.models import AccountStatus, BadgeType, UserRole, VerificationStatus
from backend.schemas.profile import (
    CompanyDocumentCreate,
    CompanyDocumentOut,
    CompanyProfileOut,
    CompanyPublicOut,
    EmployeeProfileOut,
    EmployeePublicOut,
)
from backend.schemas.quiz import CompanyQuizCreate, EmployeeQuizCreate


class EmployeeRegisterRequest(BaseModel):
    """Employee registration payload enforcing the 8-field Employee Assessment Quiz."""

    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    headline: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=120)
    education: list[Any] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    experience: list[Any] = Field(default_factory=list)
    resume_url: str | None = Field(default=None, max_length=500)
    quiz: EmployeeQuizCreate

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("name must be at least 2 characters.")
        return cleaned


class AdministrationRegisterRequest(BaseModel):
    """Company registration payload enforcing 9-field Company Quiz and verification documents."""

    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    description: str | None = None
    is_startup: bool = False
    quiz: CompanyQuizCreate
    documents: list[CompanyDocumentCreate] = Field(..., min_length=1)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("name must be at least 2 characters.")
        return cleaned


class LoginRequest(BaseModel):
    """JSON login payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    """Password change request for authenticated users."""

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    """Authenticated user account summary."""

    model_config = ConfigDict(from_attributes=True)

    user_id: int
    name: str
    email: EmailStr
    role: UserRole
    account_status: AccountStatus
    activity_streak: int
    last_active_date: date | None
    created_at: datetime


class AuthMeResponse(BaseModel):
    """Current authenticated user and role-specific profile."""

    user: UserOut
    employee_profile: EmployeeProfileOut | None = None
    company_profile: CompanyProfileOut | None = None


class TokenResponse(BaseModel):
    """JWT access token response returned on registration and login."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut
    employee_profile: EmployeeProfileOut | None = None
    company_profile: CompanyProfileOut | None = None
    flagged_for_admin_review: bool = False


class AdminVerificationUpdate(BaseModel):
    """Admin-only verification & badge assignment payload (BR-03, BR-04)."""

    verification_status: VerificationStatus
    badge_type: BadgeType
    admin_notes: str | None = Field(default=None, max_length=1000)


class AdminDocumentReviewUpdate(BaseModel):
    """Admin-only single document review update."""

    verification_status: VerificationStatus
    ai_verification_notes: str | None = Field(default=None, max_length=1000)


class DocumentAIPrescreenOut(BaseModel):
    """Result of Gemini AI document pre-screening for Admin review."""

    document: CompanyDocumentOut
    flagged_for_admin_review: bool
    ai_analysis: dict[str, Any] | None = None


class AccountStatusUpdate(BaseModel):
    """Admin-only user account status update payload."""

    account_status: AccountStatus


class DirectorySearchResponse(BaseModel):
    """Public directory search results strictly excluding Admin accounts."""

    employees: list[EmployeePublicOut]
    companies: list[CompanyPublicOut]


class ActiveInactiveBreakdown(BaseModel):
    """Account status distribution across platform users (excluding Admin)."""

    active: int
    inactive: int
    suspended: int


class ActivityStatsOut(BaseModel):
    """Live platform engagement and streak metrics."""

    active_today: int
    average_activity_streak: float
    max_activity_streak: int
    total_posts: int
    total_messages: int
    completed_daily_challenges: int


class ReportedAccountsSummary(BaseModel):
    """Summary of moderation reports and reported accounts."""

    total_reports: int
    open_reports: int
    distinct_reported_users: int


class ModerationControlsOut(BaseModel):
    """Actionable Admin moderation counters and control endpoints."""

    open_reports_count: int
    suspended_accounts_count: int
    flagged_companies_count: int
    report_resolution_endpoint: str = "/api/internal-admin-portal/reports/{report_id}"
    user_suspension_endpoint: str = "/api/internal-admin-portal/users/{user_id}/status"


class AdminAnalyticsOut(BaseModel):
    """Live Admin Dashboard analytics metrics (FR-44 to FR-46)."""

    total_employees: int
    total_companies: int
    total_job_postings: int
    open_job_postings: int
    closed_job_postings: int
    total_applications: int
    applications_by_status: dict[str, int]
    withdrawn_applications: int
    pending_company_verifications: int
    reported_accounts: ReportedAccountsSummary
    active_vs_inactive_users: ActiveInactiveBreakdown
    activity_stats: ActivityStatsOut
    moderation_controls: ModerationControlsOut


class AdminReportAction(BaseModel):
    """Admin moderation action on a user report with optional account suspension."""

    status: Literal["Open", "Resolved", "Dismissed"]
    suspend_reported_user: bool = False
