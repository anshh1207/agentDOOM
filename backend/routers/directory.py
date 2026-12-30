"""Public directory search strictly excluding hidden Admin accounts (FR-03, BR-01)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import (
    AccountStatus,
    CompanyProfile,
    EmployeeProfile,
    User,
    UserRole,
)
from backend.schemas.auth import DirectorySearchResponse
from backend.schemas.profile import CompanyPublicOut, EmployeePublicOut

router = APIRouter(prefix="/api/directory", tags=["Directory"])


@router.get("/search", response_model=DirectorySearchResponse)
def search_directory(
    q: str | None = Query(default=None, min_length=1, max_length=120),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DirectorySearchResponse:
    """
    Search public Employee and Company profiles.

    Strictly filters out UserRole.ADMIN and non-active accounts.
    """
    emp_query = (
        db.query(EmployeeProfile, User)
        .join(User, EmployeeProfile.user_id == User.user_id)
        .filter(
            User.role == UserRole.EMPLOYEE,
            User.account_status == AccountStatus.ACTIVE,
        )
    )
    comp_query = (
        db.query(CompanyProfile, User)
        .join(User, CompanyProfile.user_id == User.user_id)
        .filter(
            User.role == UserRole.ADMINISTRATION,
            User.account_status == AccountStatus.ACTIVE,
        )
    )

    if q:
        term = f"%{q.strip()}%"
        emp_query = emp_query.filter(
            or_(
                User.name.ilike(term),
                EmployeeProfile.headline.ilike(term),
                EmployeeProfile.location.ilike(term),
            )
        )
        comp_query = comp_query.filter(
            or_(
                CompanyProfile.company_name.ilike(term),
                CompanyProfile.industry.ilike(term),
                User.name.ilike(term),
            )
        )

    employees = [
        EmployeePublicOut(
            employee_id=emp.employee_id,
            user_id=user.user_id,
            name=user.name,
            role=user.role,
            activity_streak=user.activity_streak,
            headline=emp.headline,
            location=emp.location,
            education=emp.education or [],
            skills=emp.skills or [],
            experience=emp.experience or [],
            resume_url=emp.resume_url,
            profile_completion_score=emp.profile_completion_score,
        )
        for emp, user in emp_query.limit(limit).all()
    ]

    companies = [
        CompanyPublicOut(
            company_id=comp.company_id,
            user_id=user.user_id,
            name=user.name,
            role=user.role,
            company_name=comp.company_name,
            website=comp.website,
            industry=comp.industry,
            company_size=comp.company_size,
            description=comp.description,
            is_startup=comp.is_startup,
            badge_type=comp.badge_type,
            verification_status=comp.verification_status,
        )
        for comp, user in comp_query.limit(limit).all()
    ]

    return DirectorySearchResponse(employees=employees, companies=companies)
