"""Pydantic v2 schemas for Employee (8-field) and Company (9-field) Assessment Quizzes."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_non_empty_str(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty.")
    return cleaned


def _clean_str_list(values: list[str], field_name: str, require_non_empty: bool = True) -> list[str]:
    cleaned = [item.strip() for item in values if isinstance(item, str) and item.strip()]
    if require_non_empty and not cleaned:
        raise ValueError(f"{field_name} must contain at least one non-empty entry.")
    return cleaned


class EmployeeQuizCreate(BaseModel):
    """8-field Employee Assessment Quiz required for Employee onboarding (FR-07)."""

    qualifications: str = Field(..., min_length=2, max_length=255)
    tech_nontech_skills: list[str] = Field(..., min_length=1)
    certifications: list[str] = Field(default_factory=list)
    work_experience_years: float = Field(..., ge=0.0, le=80.0)
    areas_of_interest: list[str] = Field(..., min_length=1)
    preferred_role: str = Field(..., min_length=2, max_length=150)
    expected_salary: float = Field(..., gt=0.0)
    preferred_location: str = Field(..., min_length=2, max_length=120)

    @field_validator("qualifications", "preferred_role", "preferred_location")
    @classmethod
    def validate_strings(cls, v: str, info) -> str:
        return _clean_non_empty_str(v, info.field_name)

    @field_validator("tech_nontech_skills", "areas_of_interest")
    @classmethod
    def validate_required_lists(cls, v: list[str], info) -> list[str]:
        return _clean_str_list(v, info.field_name, require_non_empty=True)

    @field_validator("certifications")
    @classmethod
    def validate_certifications(cls, v: list[str], info) -> list[str]:
        return _clean_str_list(v, info.field_name, require_non_empty=False)


class EmployeeQuizOut(BaseModel):
    """Serialized Employee Assessment Quiz."""

    model_config = ConfigDict(from_attributes=True)

    quiz_id: int
    employee_id: int
    qualifications: str
    tech_nontech_skills: list[str]
    certifications: list[str]
    work_experience_years: float
    areas_of_interest: list[str]
    preferred_role: str
    expected_salary: float
    preferred_location: str
    completed_at: datetime


class CompanyQuizCreate(BaseModel):
    """9-field Company Assessment Quiz required for Administration onboarding (FR-08)."""

    # Company Profile onboarding fields (4 fields)
    company_name: str = Field(..., min_length=2, max_length=200)
    industry: str = Field(..., min_length=2, max_length=120)
    company_size: str = Field(..., min_length=1, max_length=50)
    website: str = Field(..., min_length=3, max_length=255)

    # CompanyQuiz table fields (5 fields)
    registration_info: str = Field(..., min_length=2, max_length=255)
    available_positions: list[str] = Field(..., min_length=1)
    required_skills: list[str] = Field(..., min_length=1)
    vacancy_count: int = Field(..., ge=1)
    salary_offered_range: str = Field(..., min_length=1, max_length=100)

    @field_validator(
        "company_name",
        "industry",
        "company_size",
        "website",
        "registration_info",
        "salary_offered_range",
    )
    @classmethod
    def validate_strings(cls, v: str, info) -> str:
        return _clean_non_empty_str(v, info.field_name)

    @field_validator("available_positions", "required_skills")
    @classmethod
    def validate_required_lists(cls, v: list[str], info) -> list[str]:
        return _clean_str_list(v, info.field_name, require_non_empty=True)


class CompanyQuizOut(BaseModel):
    """Serialized Company Assessment Quiz."""

    model_config = ConfigDict(from_attributes=True)

    company_quiz_id: int
    company_id: int
    registration_info: str
    available_positions: list[str]
    required_skills: list[str]
    vacancy_count: int
    salary_offered_range: str
    completed_at: datetime
