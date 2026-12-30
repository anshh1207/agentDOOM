"""Pydantic v2 schemas for Employee & Company profiles and verification documents."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from backend.models import BadgeType, UserRole, VerificationStatus
from backend.schemas.quiz import CompanyQuizOut, EmployeeQuizOut


class CompanyDocumentCreate(BaseModel):
    """Verification document metadata submitted during company onboarding."""

    document_type: str = Field(..., min_length=2, max_length=100)
    file_url: str = Field(..., min_length=1, max_length=500)
    expiry_date: date | None = None

    @field_validator("document_type", "file_url")
    @classmethod
    def validate_non_empty(cls, v: str, info) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} must not be empty.")
        return cleaned


class CompanyDocumentOut(BaseModel):
    """Serialized company verification document."""

    model_config = ConfigDict(from_attributes=True)

    document_id: int
    company_id: int
    document_type: str
    file_url: str
    expiry_date: date | None
    ai_verification_notes: str | None
    verification_status: VerificationStatus
    uploaded_at: datetime

    @computed_field
    @property
    def flagged_for_admin_review(self) -> bool:
        return bool(
            self.ai_verification_notes
            and self.ai_verification_notes.startswith("FLAGGED:")
        )


class EmployeeProfileUpdate(BaseModel):
    """Allowed fields for updating an Employee profile."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=120)
    headline: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=120)
    education: list[Any] | None = None
    skills: list[str] | None = None
    experience: list[Any] | None = None
    resume_url: str | None = Field(default=None, max_length=500)


class EmployeeProfileOut(BaseModel):
    """Full Employee profile representation for authenticated owner."""

    model_config = ConfigDict(from_attributes=True)

    employee_id: int
    user_id: int
    headline: str | None
    location: str | None
    education: list[Any]
    skills: list[str]
    experience: list[Any]
    resume_url: str | None
    extracted_resume_data: dict[str, Any]
    profile_completion_score: int
    quiz: EmployeeQuizOut | None = None


class EmployeePublicOut(BaseModel):
    """Public directory Employee profile (never exposes private Admin/auth fields)."""

    employee_id: int
    user_id: int
    name: str
    role: UserRole
    activity_streak: int
    headline: str | None
    location: str | None
    education: list[Any]
    skills: list[str]
    experience: list[Any]
    resume_url: str | None
    profile_completion_score: int


class CompanyProfileUpdate(BaseModel):
    """Allowed fields for updating a Company profile (badges/verification strictly excluded)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=120)
    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    website: str | None = Field(default=None, max_length=255)
    industry: str | None = Field(default=None, max_length=120)
    company_size: str | None = Field(default=None, max_length=50)
    description: str | None = None
    is_startup: bool | None = None


class CompanyProfileOut(BaseModel):
    """Full Company profile representation for Administration owner / Admin."""

    model_config = ConfigDict(from_attributes=True)

    company_id: int
    user_id: int
    company_name: str
    website: str | None
    industry: str | None
    company_size: str | None
    description: str | None
    is_startup: bool
    badge_type: BadgeType
    verification_status: VerificationStatus
    quiz: CompanyQuizOut | None = None
    documents: list[CompanyDocumentOut] = Field(default_factory=list)


class CompanyPublicOut(BaseModel):
    """Public directory Company profile."""

    company_id: int
    user_id: int
    name: str
    role: UserRole
    company_name: str
    website: str | None
    industry: str | None
    company_size: str | None
    description: str | None
    is_startup: bool
    badge_type: BadgeType
    verification_status: VerificationStatus
