"""Pydantic v2 schemas for Job Posts, Filters, AI Recommendations, and Saved Jobs."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.models import BadgeType, JobStatus, JobType, VerificationStatus


def _clean_skills(values: list[str]) -> list[str]:
    cleaned = [v.strip() for v in values if isinstance(v, str) and v.strip()]
    if not cleaned:
        raise ValueError("required_skills must contain at least one skill.")
    return cleaned


class JobPostCreate(BaseModel):
    """Payload for a Company (Administration) creating a job post."""

    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=10)
    required_skills: list[str] = Field(..., min_length=1)
    qualifications: str | None = Field(default=None, max_length=255)
    job_type: JobType = JobType.FULL_TIME
    salary_min: float | None = Field(default=None, ge=0.0)
    salary_max: float | None = Field(default=None, ge=0.0)
    location: str = Field(..., min_length=2, max_length=120)
    vacancies: int = Field(default=1, ge=1)
    status: JobStatus = JobStatus.OPEN

    @field_validator("title", "description", "location")
    @classmethod
    def clean_text(cls, v: str, info) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} must not be empty.")
        return cleaned

    @field_validator("required_skills")
    @classmethod
    def validate_skills(cls, v: list[str]) -> list[str]:
        return _clean_skills(v)

    @model_validator(mode="after")
    def validate_salary_range(self):
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError("salary_max must be greater than or equal to salary_min.")
        return self


class JobPostUpdate(BaseModel):
    """Payload for updating an existing job post."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, min_length=10)
    required_skills: list[str] | None = Field(default=None, min_length=1)
    qualifications: str | None = Field(default=None, max_length=255)
    job_type: JobType | None = None
    salary_min: float | None = Field(default=None, ge=0.0)
    salary_max: float | None = Field(default=None, ge=0.0)
    location: str | None = Field(default=None, min_length=2, max_length=120)
    vacancies: int | None = Field(default=None, ge=1)
    status: JobStatus | None = None

    @field_validator("required_skills")
    @classmethod
    def validate_skills(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return _clean_skills(v)

    @model_validator(mode="after")
    def validate_salary_range(self):
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValueError("salary_max must be greater than or equal to salary_min.")
        return self


class JobStatusUpdate(BaseModel):
    """Toggle job status between Open and Closed."""

    status: JobStatus


class CompanyBadgeSummary(BaseModel):
    """Lightweight company info embedded in job listings."""

    model_config = ConfigDict(from_attributes=True)

    company_id: int
    company_name: str
    industry: str | None
    badge_type: BadgeType
    verification_status: VerificationStatus
    is_startup: bool


class JobPostOut(BaseModel):
    """Serialized job post with optional company summary."""

    model_config = ConfigDict(from_attributes=True)

    job_id: int
    company_id: int
    title: str
    description: str
    required_skills: list[str]
    qualifications: str | None
    job_type: JobType
    salary_min: float | None
    salary_max: float | None
    location: str | None
    vacancies: int
    status: JobStatus
    views_count: int
    created_at: datetime
    company: CompanyBadgeSummary | None = None


class JobRecommendationOut(BaseModel):
    """AI-ranked job recommendation with compatibility score and missing skills."""

    job: JobPostOut
    match_score: float
    match_explanation: str
    missing_skills: list[str]
    computed_at: datetime
