"""Authentication, quiz-gated registration, and account session routes (FR-01 to FR-10)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    AccountStatus,
    BadgeType,
    CompanyDocument,
    CompanyProfile,
    CompanyQuiz,
    EmployeeProfile,
    EmployeeQuiz,
    User,
    UserRole,
    VerificationStatus,
)
from backend.schemas.auth import (
    AdministrationRegisterRequest,
    AuthMeResponse,
    ChangePasswordRequest,
    EmployeeRegisterRequest,
    LoginRequest,
    TokenResponse,
    UserOut,
)
from backend.schemas.profile import CompanyProfileOut, EmployeeProfileOut
from backend.security import (
    create_access_token,
    get_current_user,
    hash_password,
    needs_password_rehash,
    require_role,
    verify_password,
)
from backend.services.profile_service import (
    calculate_profile_completion_score,
    update_daily_activity_streak,
)
from backend.services.verification_service import (
    get_mime_type_for_path,
    prescreen_company_document,
    resolve_uploaded_file_path,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & Onboarding"])


def _load_user_with_profiles(db: Session, user_id: int) -> User:
    """Load user alongside optional employee/company profiles and quiz/documents."""
    return (
        db.query(User)
        .options(
            joinedload(User.employee_profile).joinedload(EmployeeProfile.quiz),
            joinedload(User.company_profile).joinedload(CompanyProfile.quiz),
            joinedload(User.company_profile).joinedload(CompanyProfile.documents),
        )
        .filter(User.user_id == user_id)
        .one()
    )


def build_token_response(
    user: User,
    access_token: str,
    flagged_for_admin_review: bool = False,
) -> TokenResponse:
    """Build standardized TokenResponse with role-appropriate profile."""
    emp_out = (
        EmployeeProfileOut.model_validate(user.employee_profile)
        if user.employee_profile is not None
        else None
    )
    comp_out = (
        CompanyProfileOut.model_validate(user.company_profile)
        if user.company_profile is not None
        else None
    )
    return TokenResponse(
        access_token=access_token,
        user=UserOut.model_validate(user),
        employee_profile=emp_out,
        company_profile=comp_out,
        flagged_for_admin_review=flagged_for_admin_review,
    )


def authenticate_and_issue_token(
    db: Session,
    email: str,
    password: str,
    allowed_roles: tuple[UserRole, ...],
    hide_admin: bool = True,
) -> TokenResponse:
    """Validate credentials, enforce role & status rules, update streak, and issue JWT."""
    normalized_email = email.strip().lower()
    user = (
        db.query(User)
        .filter(func.lower(User.email) == normalized_email)
        .first()
    )

    if user is None or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    # Admin accounts must stay 100% hidden from public authentication endpoints.
    if hide_admin and user.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.role not in allowed_roles:
        allowed_labels = ", ".join(r.value for r in allowed_roles)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This login endpoint is restricted to {allowed_labels} accounts.",
        )

    if user.account_status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is {user.account_status.value}. Access denied.",
        )

    modified = False
    if needs_password_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        modified = True

    if update_daily_activity_streak(user):
        modified = True

    if modified:
        db.add(user)
        db.commit()

    full_user = _load_user_with_profiles(db, user.user_id)
    token = create_access_token(
        user_id=full_user.user_id,
        role=full_user.role,
        email=full_user.email,
    )
    return build_token_response(full_user, token)


def _ensure_email_available(db: Session, email: str) -> str:
    """Normalize email and reject duplicates with HTTP 409."""
    normalized = email.strip().lower()
    existing = (
        db.query(User)
        .filter(func.lower(User.email) == normalized)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    return normalized


@router.post(
    "/register/employee",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_employee(
    payload: EmployeeRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Register an Employee account (FR-07).

    Enforces completion of the 8-field Employee Assessment Quiz and automatically
    calculates profile_completion_score.
    """
    normalized_email = _ensure_email_available(db, payload.email)

    user = User(
        name=payload.name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=UserRole.EMPLOYEE,
        account_status=AccountStatus.ACTIVE,
        activity_streak=1,
        last_active_date=date.today(),
    )
    db.add(user)
    db.flush()

    profile = EmployeeProfile(
        user_id=user.user_id,
        headline=payload.headline,
        location=payload.location,
        education=payload.education,
        skills=payload.skills,
        experience=payload.experience,
        resume_url=payload.resume_url,
    )
    db.add(profile)
    db.flush()

    quiz = EmployeeQuiz(
        employee_id=profile.employee_id,
        qualifications=payload.quiz.qualifications,
        tech_nontech_skills=payload.quiz.tech_nontech_skills,
        certifications=payload.quiz.certifications,
        work_experience_years=payload.quiz.work_experience_years,
        areas_of_interest=payload.quiz.areas_of_interest,
        preferred_role=payload.quiz.preferred_role,
        expected_salary=payload.quiz.expected_salary,
        preferred_location=payload.quiz.preferred_location,
    )
    db.add(quiz)
    db.flush()

    profile.profile_completion_score = calculate_profile_completion_score(
        profile, quiz=quiz
    )
    db.commit()

    full_user = _load_user_with_profiles(db, user.user_id)
    token = create_access_token(
        user_id=full_user.user_id,
        role=full_user.role,
        email=full_user.email,
    )
    return build_token_response(full_user, token)


@router.post(
    "/register/administration",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_administration(
    payload: AdministrationRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Register an Administration (Company) account (FR-08, FR-09).

    Enforces completion of the 9-field Company Assessment Quiz and verification
    document submission, flagging licenses valid for < 18 months for Admin review.
    """
    normalized_email = _ensure_email_available(db, payload.email)

    user = User(
        name=payload.name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=UserRole.ADMINISTRATION,
        account_status=AccountStatus.ACTIVE,
        activity_streak=1,
        last_active_date=date.today(),
    )
    db.add(user)
    db.flush()

    company = CompanyProfile(
        user_id=user.user_id,
        company_name=payload.quiz.company_name,
        website=payload.quiz.website,
        industry=payload.quiz.industry,
        company_size=payload.quiz.company_size,
        description=payload.description,
        is_startup=payload.is_startup,
        badge_type=BadgeType.NONE,
        verification_status=VerificationStatus.PENDING,
    )
    db.add(company)
    db.flush()

    quiz = CompanyQuiz(
        company_id=company.company_id,
        registration_info=payload.quiz.registration_info,
        available_positions=payload.quiz.available_positions,
        required_skills=payload.quiz.required_skills,
        vacancy_count=payload.quiz.vacancy_count,
        salary_offered_range=payload.quiz.salary_offered_range,
    )
    db.add(quiz)
    db.flush()

    flagged_any = False
    for doc_input in payload.documents:
        resolved_path = resolve_uploaded_file_path(doc_input.file_url)
        file_bytes = resolved_path.read_bytes() if resolved_path else None
        mime_type = get_mime_type_for_path(doc_input.file_url)
        is_flagged, note, _ai_result = prescreen_company_document(
            file_bytes=file_bytes,
            mime_type=mime_type,
            company=company,
            submitted_expiry_date=doc_input.expiry_date,
        )
        if is_flagged:
            flagged_any = True
        db.add(
            CompanyDocument(
                company_id=company.company_id,
                document_type=doc_input.document_type,
                file_url=doc_input.file_url,
                expiry_date=doc_input.expiry_date,
                ai_verification_notes=note,
                verification_status=VerificationStatus.PENDING,
            )
        )

    db.commit()

    full_user = _load_user_with_profiles(db, user.user_id)
    token = create_access_token(
        user_id=full_user.user_id,
        role=full_user.role,
        email=full_user.email,
    )
    return build_token_response(
        full_user,
        token,
        flagged_for_admin_review=flagged_any,
    )


@router.post("/login/employee", response_model=TokenResponse)
def login_employee(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Dedicated Employee login endpoint (FR-01, BR-02)."""
    return authenticate_and_issue_token(
        db=db,
        email=payload.email,
        password=payload.password,
        allowed_roles=(UserRole.EMPLOYEE,),
        hide_admin=True,
    )


@router.post("/login/administration", response_model=TokenResponse)
def login_administration(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Dedicated Administration (Company) login endpoint (FR-02, BR-02)."""
    return authenticate_and_issue_token(
        db=db,
        email=payload.email,
        password=payload.password,
        allowed_roles=(UserRole.ADMINISTRATION,),
        hide_admin=True,
    )


@router.post("/login", response_model=TokenResponse)
def login_public(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Standard login for Employee and Administration accounts (Admin excluded)."""
    return authenticate_and_issue_token(
        db=db,
        email=payload.email,
        password=payload.password,
        allowed_roles=(UserRole.EMPLOYEE, UserRole.ADMINISTRATION),
        hide_admin=True,
    )


@router.post("/token", response_model=TokenResponse)
def login_oauth2_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """OAuth2 password-flow compatible token endpoint for OpenAPI/Swagger UI."""
    return authenticate_and_issue_token(
        db=db,
        email=form_data.username,
        password=form_data.password,
        allowed_roles=(UserRole.EMPLOYEE, UserRole.ADMINISTRATION),
        hide_admin=True,
    )


@router.get("/me", response_model=AuthMeResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    """Return authenticated user account and role-specific profile."""
    full_user = _load_user_with_profiles(db, current_user.user_id)
    return AuthMeResponse(
        user=UserOut.model_validate(full_user),
        employee_profile=(
            EmployeeProfileOut.model_validate(full_user.employee_profile)
            if full_user.employee_profile is not None
            else None
        ),
        company_profile=(
            CompanyProfileOut.model_validate(full_user.company_profile)
            if full_user.company_profile is not None
            else None
        ),
    )


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Update authenticated user's password after verifying current password."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    db.add(current_user)
    db.commit()
    return {"message": "Password updated successfully."}


@router.post("/logout")
def logout(
    _current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Stateless JWT logout acknowledgement."""
    return {"message": "Logged out successfully."}


@router.patch("/me/deactivate")
def deactivate_own_account(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Allow an Employee or Administration account to deactivate itself."""
    current_user.account_status = AccountStatus.INACTIVE
    db.add(current_user)
    db.commit()
    return {"message": "Account deactivated."}
