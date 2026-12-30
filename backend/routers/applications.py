"""6-state Job Application workflow and withdrawal routes (FR-24 to FR-28, BR-06, BR-07)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    Application,
    ApplicationStatus,
    CompanyProfile,
    EmployeeProfile,
    JobPost,
    JobStatus,
    Notification,
    User,
    UserRole,
)
from backend.schemas.applications import (
    ApplicationCreate,
    ApplicationOut,
    ApplicationStatusUpdate,
)
from backend.schemas.quiz import EmployeeQuizOut
from backend.security import require_role

router = APIRouter(prefix="/api/applications", tags=["Applications"])

# Strict 6-state application pipeline:
# Applied -> Under Review -> Shortlisted -> Interview Scheduled -> Selected / Rejected
ALLOWED_APPLICATION_TRANSITIONS: dict[ApplicationStatus, set[ApplicationStatus]] = {
    ApplicationStatus.APPLIED: {
        ApplicationStatus.UNDER_REVIEW,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.UNDER_REVIEW: {
        ApplicationStatus.SHORTLISTED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.SHORTLISTED: {
        ApplicationStatus.INTERVIEW_SCHEDULED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.INTERVIEW_SCHEDULED: {
        ApplicationStatus.SELECTED,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.SELECTED: set(),
    ApplicationStatus.REJECTED: set(),
}


def _serialize_application(app_row: Application) -> ApplicationOut:
    job = getattr(app_row, "job", None)
    company = getattr(job, "company", None) if job else None
    employee = getattr(app_row, "employee", None)
    emp_user = getattr(employee, "user", None) if employee else None
    emp_quiz = getattr(employee, "quiz", None) if employee else None

    return ApplicationOut(
        application_id=app_row.application_id,
        job_id=app_row.job_id,
        employee_id=app_row.employee_id,
        resume_url=app_row.resume_url,
        status=app_row.status,
        is_withdrawn=app_row.is_withdrawn,
        interview_details=app_row.interview_details,
        applied_at=app_row.applied_at,
        updated_at=app_row.updated_at,
        job_title=job.title if job else None,
        company_name=company.company_name if company else None,
        applicant_name=emp_user.name if emp_user else None,
        applicant_headline=employee.headline if employee else None,
        applicant_location=employee.location if employee else None,
        applicant_skills=(employee.skills or []) if employee else [],
        applicant_completion_score=(
            employee.profile_completion_score if employee else None
        ),
        applicant_quiz=(
            EmployeeQuizOut.model_validate(emp_quiz) if emp_quiz is not None else None
        ),
    )


def _load_application_or_404(db: Session, application_id: int) -> Application:
    app_row = (
        db.query(Application)
        .options(
            joinedload(Application.job).joinedload(JobPost.company),
            joinedload(Application.employee).joinedload(EmployeeProfile.user),
            joinedload(Application.employee).joinedload(EmployeeProfile.quiz),
        )
        .filter(Application.application_id == application_id)
        .first()
    )
    if app_row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )
    return app_row


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def apply_to_job(
    payload: ApplicationCreate,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """
    Submit a job application as an Employee (FR-24, BR-06).

    Rejects applications to Closed jobs immediately with HTTP 400.
    """
    employee = (
        db.query(EmployeeProfile)
        .filter(EmployeeProfile.user_id == current_user.user_id)
        .first()
    )
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found.",
        )

    job = (
        db.query(JobPost)
        .options(joinedload(JobPost.company))
        .filter(JobPost.job_id == payload.job_id)
        .first()
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )

    if job.status == JobStatus.CLOSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This job posting is closed and is not accepting new applications.",
        )

    effective_resume = (
        payload.resume_url.strip()
        if payload.resume_url and payload.resume_url.strip()
        else employee.resume_url
    )
    if not effective_resume:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A resume is required before applying to a job.",
        )

    existing = (
        db.query(Application)
        .filter(
            Application.job_id == job.job_id,
            Application.employee_id == employee.employee_id,
        )
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already submitted an application for this job.",
        )

    application = Application(
        job_id=job.job_id,
        employee_id=employee.employee_id,
        resume_url=effective_resume,
        status=ApplicationStatus.APPLIED,
        is_withdrawn=False,
    )
    db.add(application)

    if job.company is not None:
        db.add(
            Notification(
                user_id=job.company.user_id,
                notification_type="Application",
                message=f"{current_user.name} applied for {job.title}.",
            )
        )

    db.commit()
    loaded = _load_application_or_404(db, application.application_id)
    return _serialize_application(loaded)


@router.get("/me", response_model=list[ApplicationOut])
def list_my_applications(
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    include_withdrawn: bool = Query(default=True),
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> list[ApplicationOut]:
    """List applications submitted by the authenticated Employee."""
    employee = (
        db.query(EmployeeProfile)
        .filter(EmployeeProfile.user_id == current_user.user_id)
        .first()
    )
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found.",
        )

    query = (
        db.query(Application)
        .options(
            joinedload(Application.job).joinedload(JobPost.company),
            joinedload(Application.employee).joinedload(EmployeeProfile.user),
            joinedload(Application.employee).joinedload(EmployeeProfile.quiz),
        )
        .filter(Application.employee_id == employee.employee_id)
    )
    if status_filter is not None:
        query = query.filter(Application.status == status_filter)
    if not include_withdrawn:
        query = query.filter(Application.is_withdrawn.is_(False))

    rows = query.order_by(Application.applied_at.desc()).all()
    return [_serialize_application(r) for r in rows]


@router.get("/job/{job_id}", response_model=list[ApplicationOut])
def list_applications_for_job(
    job_id: int,
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    include_withdrawn: bool = Query(default=False),
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> list[ApplicationOut]:
    """List applications for a Company's job posting."""
    company = (
        db.query(CompanyProfile)
        .filter(CompanyProfile.user_id == current_user.user_id)
        .first()
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found.",
        )

    job = db.query(JobPost).filter(JobPost.job_id == job_id).first()
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )
    if job.company_id != company.company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view applications for this job.",
        )

    query = (
        db.query(Application)
        .options(
            joinedload(Application.job).joinedload(JobPost.company),
            joinedload(Application.employee).joinedload(EmployeeProfile.user),
            joinedload(Application.employee).joinedload(EmployeeProfile.quiz),
        )
        .filter(Application.job_id == job_id)
    )
    if status_filter is not None:
        query = query.filter(Application.status == status_filter)
    if not include_withdrawn:
        query = query.filter(Application.is_withdrawn.is_(False))

    rows = query.order_by(Application.applied_at.desc()).all()
    return [_serialize_application(r) for r in rows]


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application_detail(
    application_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """View a single application (restricted to applicant Employee or owning Company)."""
    app_row = _load_application_or_404(db, application_id)
    is_applicant = (
        app_row.employee is not None
        and app_row.employee.user_id == current_user.user_id
    )
    is_owner_company = (
        app_row.job is not None
        and app_row.job.company is not None
        and app_row.job.company.user_id == current_user.user_id
    )
    if not (is_applicant or is_owner_company):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this application.",
        )
    return _serialize_application(app_row)


@router.patch("/{application_id}/status", response_model=ApplicationOut)
def advance_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """
    Advance an application through the strict 6-state pipeline (BR-07):
    Applied -> Under Review -> Shortlisted -> Interview Scheduled -> Selected / Rejected.
    """
    app_row = _load_application_or_404(db, application_id)
    company = (
        db.query(CompanyProfile)
        .filter(CompanyProfile.user_id == current_user.user_id)
        .first()
    )
    if company is None or app_row.job is None or app_row.job.company_id != company.company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this application.",
        )

    if app_row.is_withdrawn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update status of a withdrawn application.",
        )

    allowed_next = ALLOWED_APPLICATION_TRANSITIONS.get(app_row.status, set())
    if payload.status not in allowed_next:
        allowed_labels = (
            ", ".join(s.value for s in sorted(allowed_next, key=lambda x: x.value))
            or "None (terminal state)"
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid status transition from '{app_row.status.value}' to "
                f"'{payload.status.value}'. Allowed next states: {allowed_labels}."
            ),
        )

    app_row.status = payload.status
    if payload.interview_details is not None:
        app_row.interview_details = payload.interview_details

    if app_row.employee is not None:
        db.add(
            Notification(
                user_id=app_row.employee.user_id,
                notification_type="Application",
                message=(
                    f"Your application for {app_row.job.title} moved to "
                    f"'{payload.status.value}'."
                ),
            )
        )

    db.add(app_row)
    db.commit()
    loaded = _load_application_or_404(db, app_row.application_id)
    return _serialize_application(loaded)


@router.patch("/{application_id}/withdraw", response_model=ApplicationOut)
def withdraw_application(
    application_id: int,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    """Allow an Employee to withdraw an active application (BR-07)."""
    app_row = _load_application_or_404(db, application_id)
    if app_row.employee is None or app_row.employee.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to withdraw this application.",
        )

    if app_row.is_withdrawn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Application is already withdrawn.",
        )

    if app_row.status in {ApplicationStatus.SELECTED, ApplicationStatus.REJECTED}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot withdraw a finalized application in status '{app_row.status.value}'.",
        )

    app_row.is_withdrawn = True
    if app_row.job is not None and app_row.job.company is not None:
        db.add(
            Notification(
                user_id=app_row.job.company.user_id,
                notification_type="Application",
                message=f"{current_user.name} withdrew their application for {app_row.job.title}.",
            )
        )

    db.add(app_row)
    db.commit()
    loaded = _load_application_or_404(db, app_row.application_id)
    return _serialize_application(loaded)
