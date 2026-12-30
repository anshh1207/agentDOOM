"""Employee profile management, resume upload, quiz update, and directory routes."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import AccountStatus, EmployeeProfile, User, UserRole
from backend.schemas.profile import (
    EmployeeProfileOut,
    EmployeeProfileUpdate,
    EmployeePublicOut,
)
from backend.schemas.quiz import EmployeeQuizCreate
from backend.security import require_role
from backend.services.profile_service import (
    apply_parsed_resume_to_profile,
    calculate_profile_completion_score,
)
from backend.services.verification_service import (
    ALLOWED_RESUME_EXTENSIONS,
    get_mime_type_for_path,
    save_uploaded_file_with_bytes,
)

router = APIRouter(prefix="/api/employees", tags=["Employees"])


def _get_employee_profile_or_404(db: Session, user_id: int) -> EmployeeProfile:
    profile = (
        db.query(EmployeeProfile)
        .options(joinedload(EmployeeProfile.quiz))
        .filter(EmployeeProfile.user_id == user_id)
        .first()
    )
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found.",
        )
    return profile


def _to_public_employee(emp: EmployeeProfile, user: User) -> EmployeePublicOut:
    return EmployeePublicOut(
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


@router.get("/me", response_model=EmployeeProfileOut)
def get_my_employee_profile(
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> EmployeeProfileOut:
    """Return the authenticated Employee's profile, quiz, and completion score."""
    profile = _get_employee_profile_or_404(db, current_user.user_id)
    return EmployeeProfileOut.model_validate(profile)


@router.put("/me", response_model=EmployeeProfileOut)
def update_my_employee_profile(
    payload: EmployeeProfileUpdate,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> EmployeeProfileOut:
    """Update Employee profile fields and recalculate profile_completion_score."""
    profile = _get_employee_profile_or_404(db, current_user.user_id)
    updates = payload.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        current_user.name = updates.pop("name").strip()
        db.add(current_user)
    else:
        updates.pop("name", None)

    for field, value in updates.items():
        setattr(profile, field, value)

    profile.profile_completion_score = calculate_profile_completion_score(
        profile, quiz=profile.quiz
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return EmployeeProfileOut.model_validate(profile)


@router.put("/me/quiz", response_model=EmployeeProfileOut)
def update_my_employee_quiz(
    payload: EmployeeQuizCreate,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> EmployeeProfileOut:
    """Update the 8-field Employee Assessment Quiz and recalculate completion score."""
    profile = _get_employee_profile_or_404(db, current_user.user_id)
    if profile.quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee assessment quiz record not found.",
        )

    for field, value in payload.model_dump().items():
        setattr(profile.quiz, field, value)

    profile.profile_completion_score = calculate_profile_completion_score(
        profile, quiz=profile.quiz
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return EmployeeProfileOut.model_validate(profile)


@router.post("/me/resume", response_model=EmployeeProfileOut)
async def upload_my_resume(
    file: UploadFile = File(...),
    auto_fill: bool = Query(default=True),
    overwrite_existing: bool = Query(default=False),
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> EmployeeProfileOut:
    """
    Upload a resume file, auto-fill EmployeeProfile from PDF via Gemini AI,
    and recalculate profile_completion_score.
    """
    profile = _get_employee_profile_or_404(db, current_user.user_id)
    file_url, _size, file_bytes = await save_uploaded_file_with_bytes(
        upload_file=file,
        subdir="resumes",
        allowed_extensions=ALLOWED_RESUME_EXTENSIONS,
    )
    profile.resume_url = file_url
    mime_type = get_mime_type_for_path(file.filename or file_url)
    if auto_fill and mime_type == "application/pdf":
        apply_parsed_resume_to_profile(
            profile=profile,
            file_bytes=file_bytes,
            mime_type=mime_type,
            overwrite_existing=overwrite_existing,
        )
    else:
        profile.profile_completion_score = calculate_profile_completion_score(
            profile, quiz=profile.quiz
        )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return EmployeeProfileOut.model_validate(profile)


@router.get("", response_model=list[EmployeePublicOut])
def list_employees(
    q: str | None = Query(default=None, min_length=1, max_length=120),
    location: str | None = Query(default=None, min_length=1, max_length=120),
    skill: str | None = Query(default=None, min_length=1, max_length=80),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[EmployeePublicOut]:
    """List active Employee profiles (Admin accounts strictly excluded)."""
    query = (
        db.query(EmployeeProfile, User)
        .join(User, EmployeeProfile.user_id == User.user_id)
        .filter(
            User.role == UserRole.EMPLOYEE,
            User.account_status == AccountStatus.ACTIVE,
        )
    )

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                User.name.ilike(term),
                EmployeeProfile.headline.ilike(term),
            )
        )
    if location:
        query = query.filter(EmployeeProfile.location.ilike(f"%{location.strip()}%"))

    rows = query.order_by(EmployeeProfile.employee_id.desc()).all()

    if skill:
        target = skill.strip().lower()
        rows = [
            (emp, user)
            for emp, user in rows
            if any(target in str(s).lower() for s in (emp.skills or []))
        ]

    sliced = rows[offset : offset + limit]
    return [_to_public_employee(emp, user) for emp, user in sliced]


@router.get("/{employee_id}", response_model=EmployeePublicOut)
def get_employee_by_id(
    employee_id: int,
    db: Session = Depends(get_db),
) -> EmployeePublicOut:
    """View a public Employee profile by ID."""
    row = (
        db.query(EmployeeProfile, User)
        .join(User, EmployeeProfile.user_id == User.user_id)
        .filter(
            EmployeeProfile.employee_id == employee_id,
            User.role == UserRole.EMPLOYEE,
            User.account_status == AccountStatus.ACTIVE,
        )
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found.",
        )
    emp, user = row
    return _to_public_employee(emp, user)
