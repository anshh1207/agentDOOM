"""Hidden Internal Admin Portal routes restricted strictly to UserRole.ADMIN (FR-03, FR-11 to FR-15)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    AccountStatus,
    Application,
    ApplicationStatus,
    BadgeType,
    CompanyDocument,
    CompanyProfile,
    DailyChallenge,
    JobPost,
    JobStatus,
    Message,
    Notification,
    Post,
    Report,
    User,
    UserRole,
    VerificationStatus,
)
from backend.routers.auth import authenticate_and_issue_token
from backend.schemas.auth import (
    AccountStatusUpdate,
    ActiveInactiveBreakdown,
    ActivityStatsOut,
    AdminAnalyticsOut,
    AdminDocumentReviewUpdate,
    AdminReportAction,
    AdminVerificationUpdate,
    DocumentAIPrescreenOut,
    LoginRequest,
    ModerationControlsOut,
    ReportedAccountsSummary,
    TokenResponse,
    UserOut,
)
from backend.schemas.engagement import ReportOut
from backend.schemas.profile import CompanyDocumentOut, CompanyProfileOut
from backend.security import require_role
from backend.services.verification_service import (
    get_mime_type_for_path,
    prescreen_company_document,
    resolve_uploaded_file_path,
)

router = APIRouter(
    prefix="/api/internal-admin-portal",
    tags=["Internal Admin Portal"],
)


def _get_company_or_404(db: Session, company_id: int) -> CompanyProfile:
    company = (
        db.query(CompanyProfile)
        .options(
            joinedload(CompanyProfile.quiz),
            joinedload(CompanyProfile.documents),
        )
        .filter(CompanyProfile.company_id == company_id)
        .first()
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found.",
        )
    return company


@router.post("/login", response_model=TokenResponse)
def admin_portal_login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Hidden Admin login endpoint restricted strictly to UserRole.ADMIN."""
    return authenticate_and_issue_token(
        db=db,
        email=payload.email,
        password=payload.password,
        allowed_roles=(UserRole.ADMIN,),
        hide_admin=False,
    )


@router.get("/me", response_model=UserOut)
def admin_portal_me(
    current_admin: User = Depends(require_role(UserRole.ADMIN)),
) -> UserOut:
    """Return authenticated Admin identity."""
    return UserOut.model_validate(current_admin)


@router.get("/users", response_model=list[UserOut])
def admin_list_users(
    role: UserRole | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """List platform users for Admin oversight."""
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role)
    users = query.order_by(User.user_id.asc()).offset(offset).limit(limit).all()
    return [UserOut.model_validate(u) for u in users]


@router.patch("/users/{user_id}/status", response_model=UserOut)
def admin_update_user_status(
    user_id: int,
    payload: AccountStatusUpdate,
    current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update a user's account status (Active / Inactive / Suspended)."""
    if user_id == current_admin.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin cannot change their own account status.",
        )

    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    user.account_status = payload.account_status
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/companies", response_model=list[CompanyProfileOut])
def admin_list_companies(
    verification_status: VerificationStatus | None = Query(default=None),
    badge_type: BadgeType | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[CompanyProfileOut]:
    """List all companies for Admin verification & badge management."""
    query = db.query(CompanyProfile).options(
        joinedload(CompanyProfile.quiz),
        joinedload(CompanyProfile.documents),
    )
    if verification_status is not None:
        query = query.filter(
            CompanyProfile.verification_status == verification_status
        )
    if badge_type is not None:
        query = query.filter(CompanyProfile.badge_type == badge_type)

    companies = (
        query.order_by(CompanyProfile.company_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [CompanyProfileOut.model_validate(c) for c in companies]


@router.get("/companies/flagged", response_model=list[CompanyProfileOut])
def admin_list_flagged_or_pending_companies(
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[CompanyProfileOut]:
    """List companies pending verification or flagged for < 18 months license validity."""
    companies = (
        db.query(CompanyProfile)
        .options(
            joinedload(CompanyProfile.quiz),
            joinedload(CompanyProfile.documents),
        )
        .order_by(CompanyProfile.company_id.desc())
        .all()
    )

    result: list[CompanyProfileOut] = []
    for company in companies:
        has_flagged_doc = any(
            (doc.ai_verification_notes or "").startswith("FLAGGED:")
            for doc in company.documents
        )
        if (
            company.verification_status == VerificationStatus.PENDING
            or has_flagged_doc
        ):
            result.append(CompanyProfileOut.model_validate(company))
    return result


@router.get("/companies/{company_id}", response_model=CompanyProfileOut)
def admin_get_company_detail(
    company_id: int,
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CompanyProfileOut:
    """Inspect a specific company's quiz, verification status, and documents."""
    company = _get_company_or_404(db, company_id)
    return CompanyProfileOut.model_validate(company)


@router.post(
    "/companies/{company_id}/documents/{document_id}/ai-prescreen",
    response_model=DocumentAIPrescreenOut,
)
def admin_ai_prescreen_company_document(
    company_id: int,
    document_id: int,
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DocumentAIPrescreenOut:
    """
    Run Gemini AI document verification (`verify_company_document`) on a company document
    to check 18-month validity and get a Blue_Tick / Yellow_Tick recommendation.
    """
    company = _get_company_or_404(db, company_id)
    doc = (
        db.query(CompanyDocument)
        .filter(
            CompanyDocument.document_id == document_id,
            CompanyDocument.company_id == company_id,
        )
        .first()
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company document not found.",
        )

    resolved_path = resolve_uploaded_file_path(doc.file_url)
    file_bytes = resolved_path.read_bytes() if resolved_path else None
    mime_type = get_mime_type_for_path(doc.file_url)

    is_flagged, note, ai_result = prescreen_company_document(
        file_bytes=file_bytes,
        mime_type=mime_type,
        company=company,
        submitted_expiry_date=doc.expiry_date,
    )
    doc.ai_verification_notes = note
    if doc.expiry_date is None and ai_result and ai_result.get("expiry_date"):
        try:
            doc.expiry_date = date.fromisoformat(str(ai_result["expiry_date"]))
        except ValueError:
            pass

    db.add(doc)
    db.commit()
    db.refresh(doc)

    return DocumentAIPrescreenOut(
        document=CompanyDocumentOut.model_validate(doc),
        flagged_for_admin_review=is_flagged,
        ai_analysis=ai_result,
    )


@router.patch(
    "/companies/{company_id}/documents/{document_id}/review",
    response_model=CompanyDocumentOut,
)
def admin_review_single_document(
    company_id: int,
    document_id: int,
    payload: AdminDocumentReviewUpdate,
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CompanyDocumentOut:
    """Approve or reject an individual company verification document."""
    doc = (
        db.query(CompanyDocument)
        .filter(
            CompanyDocument.document_id == document_id,
            CompanyDocument.company_id == company_id,
        )
        .first()
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company document not found.",
        )

    doc.verification_status = payload.verification_status
    if payload.ai_verification_notes is not None:
        doc.ai_verification_notes = payload.ai_verification_notes.strip()

    db.add(doc)
    db.commit()
    db.refresh(doc)
    return CompanyDocumentOut.model_validate(doc)


@router.patch(
    "/companies/{company_id}/verification",
    response_model=CompanyProfileOut,
)
def admin_verify_company(
    company_id: int,
    payload: AdminVerificationUpdate,
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CompanyProfileOut:
    """Assign verification status and badge (None / Yellow_Tick / Blue_Tick) to a company."""
    company = _get_company_or_404(db, company_id)

    company.verification_status = payload.verification_status
    company.badge_type = payload.badge_type
    for doc in company.documents:
        doc.verification_status = payload.verification_status
        if payload.admin_notes:
            existing = doc.ai_verification_notes or ""
            doc.ai_verification_notes = (
                f"{existing} | Admin: {payload.admin_notes}".strip(" |")
            )

    db.add(
        Notification(
            user_id=company.user_id,
            notification_type="Verification",
            message=(
                f"Company verification updated to {payload.verification_status.value} "
                f"with badge {payload.badge_type.value}."
            ),
        )
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyProfileOut.model_validate(company)


@router.get("/analytics", response_model=AdminAnalyticsOut)
def admin_dashboard_analytics(
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AdminAnalyticsOut:
    """
    Return live Admin dashboard analytics and moderation controls (FR-44 to FR-46).
    """
    total_employees = (
        db.query(User).filter(User.role == UserRole.EMPLOYEE).count()
    )
    total_companies = (
        db.query(User).filter(User.role == UserRole.ADMINISTRATION).count()
    )

    total_job_postings = db.query(JobPost).count()
    open_job_postings = (
        db.query(JobPost).filter(JobPost.status == JobStatus.OPEN).count()
    )
    closed_job_postings = (
        db.query(JobPost).filter(JobPost.status == JobStatus.CLOSED).count()
    )

    total_applications = db.query(Application).count()
    withdrawn_applications = (
        db.query(Application).filter(Application.is_withdrawn.is_(True)).count()
    )
    applications_by_status = {
        app_status.value: (
            db.query(Application)
            .filter(Application.status == app_status)
            .count()
        )
        for app_status in ApplicationStatus
    }

    pending_company_verifications = (
        db.query(CompanyProfile)
        .filter(CompanyProfile.verification_status == VerificationStatus.PENDING)
        .count()
    )

    flagged_company_ids = {
        row.company_id
        for row in db.query(CompanyDocument)
        .filter(CompanyDocument.ai_verification_notes.like("FLAGGED:%"))
        .all()
    }

    total_reports = db.query(Report).count()
    open_reports = db.query(Report).filter(Report.status == "Open").count()
    distinct_reported_users = (
        db.query(func.count(func.distinct(Report.reported_user_id))).scalar() or 0
    )

    non_admin_filter = User.role != UserRole.ADMIN
    active_users = (
        db.query(User)
        .filter(non_admin_filter, User.account_status == AccountStatus.ACTIVE)
        .count()
    )
    inactive_users = (
        db.query(User)
        .filter(non_admin_filter, User.account_status == AccountStatus.INACTIVE)
        .count()
    )
    suspended_users = (
        db.query(User)
        .filter(non_admin_filter, User.account_status == AccountStatus.SUSPENDED)
        .count()
    )

    today = date.today()
    active_today = (
        db.query(User)
        .filter(non_admin_filter, User.last_active_date == today)
        .count()
    )
    avg_streak = (
        db.query(func.avg(User.activity_streak)).filter(non_admin_filter).scalar()
        or 0.0
    )
    max_streak = (
        db.query(func.max(User.activity_streak)).filter(non_admin_filter).scalar()
        or 0
    )
    total_posts = db.query(Post).count()
    total_messages = db.query(Message).count()
    completed_challenges = (
        db.query(DailyChallenge)
        .filter(DailyChallenge.is_completed.is_(True))
        .count()
    )

    return AdminAnalyticsOut(
        total_employees=total_employees,
        total_companies=total_companies,
        total_job_postings=total_job_postings,
        open_job_postings=open_job_postings,
        closed_job_postings=closed_job_postings,
        total_applications=total_applications,
        applications_by_status=applications_by_status,
        withdrawn_applications=withdrawn_applications,
        pending_company_verifications=pending_company_verifications,
        reported_accounts=ReportedAccountsSummary(
            total_reports=total_reports,
            open_reports=open_reports,
            distinct_reported_users=int(distinct_reported_users),
        ),
        active_vs_inactive_users=ActiveInactiveBreakdown(
            active=active_users,
            inactive=inactive_users,
            suspended=suspended_users,
        ),
        activity_stats=ActivityStatsOut(
            active_today=active_today,
            average_activity_streak=round(float(avg_streak), 2),
            max_activity_streak=int(max_streak),
            total_posts=total_posts,
            total_messages=total_messages,
            completed_daily_challenges=completed_challenges,
        ),
        moderation_controls=ModerationControlsOut(
            open_reports_count=open_reports,
            suspended_accounts_count=suspended_users,
            flagged_companies_count=len(flagged_company_ids),
        ),
    )


def _serialize_report(db: Session, report: Report) -> ReportOut:
    reporter = db.query(User).filter(User.user_id == report.reporter_id).first()
    reported = db.query(User).filter(User.user_id == report.reported_user_id).first()
    return ReportOut(
        report_id=report.report_id,
        reporter_id=report.reporter_id,
        reported_user_id=report.reported_user_id,
        reason=report.reason,
        status=report.status,
        created_at=report.created_at,
        reporter_name=reporter.name if reporter else None,
        reported_user_name=reported.name if reported else None,
        reported_user_role=reported.role if reported else None,
    )


@router.get("/reports", response_model=list[ReportOut])
def admin_list_reports(
    status_filter: str | None = Query(default=None, alias="status"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> list[ReportOut]:
    """List user abuse/moderation reports for Admin review."""
    query = db.query(Report)
    if status_filter:
        query = query.filter(Report.status == status_filter)
    rows = (
        query.order_by(Report.created_at.desc(), Report.report_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_serialize_report(db, r) for r in rows]


@router.patch("/reports/{report_id}", response_model=ReportOut)
def admin_handle_report(
    report_id: int,
    payload: AdminReportAction,
    _current_admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> ReportOut:
    """Resolve or dismiss a user report, optionally suspending the reported account."""
    report = db.query(Report).filter(Report.report_id == report_id).first()
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found.",
        )

    report.status = payload.status
    db.add(report)

    if payload.suspend_reported_user:
        reported_user = (
            db.query(User)
            .filter(User.user_id == report.reported_user_id)
            .first()
        )
        if reported_user is not None and reported_user.role != UserRole.ADMIN:
            reported_user.account_status = AccountStatus.SUSPENDED
            db.add(reported_user)

    db.commit()
    db.refresh(report)
    return _serialize_report(db, report)
