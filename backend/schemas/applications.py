"""Pydantic v2 schemas for the 6-state Job Application workflow (FR-24 to FR-28)."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from backend.models import ApplicationStatus
from backend.schemas.quiz import EmployeeQuizOut


class ApplicationCreate(BaseModel):
    """Employee application submission payload."""

    job_id: int = Field(..., ge=1)
    resume_url: str | None = Field(default=None, max_length=500)


class ApplicationStatusUpdate(BaseModel):
    """Company status transition payload for the 6-state application pipeline."""

    status: ApplicationStatus
    interview_details: dict[str, Any] | None = None


class ApplicationOut(BaseModel):
    """Serialized job application."""

    model_config = ConfigDict(from_attributes=True)

    application_id: int
    job_id: int
    employee_id: int
    resume_url: str
    status: ApplicationStatus
    is_withdrawn: bool
    interview_details: dict[str, Any] | None
    applied_at: datetime
    updated_at: datetime
    job_title: str | None = None
    company_name: str | None = None
    applicant_name: str | None = None
    applicant_headline: str | None = None
    applicant_location: str | None = None
    applicant_skills: list[str] = Field(default_factory=list)
    applicant_completion_score: int | None = None
    applicant_quiz: EmployeeQuizOut | None = None
