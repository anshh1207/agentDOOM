"""Company Job CRUD, job search/filters, saved jobs, and AI Job Recommendations (FR-16 to FR-23)."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.config import get_settings
from backend.database import get_db
from backend.models import (
    AIMatch,
    AccountStatus,
    CompanyProfile,
    EmployeeProfile,
    JobPost,
    JobStatus,
    JobType,
    SavedJob,
    User,
    UserRole,
)
from backend.schemas.jobs import (
    JobPostCreate,
    JobPostOut,
    JobPostUpdate,
    JobRecommendationOut,
    JobStatusUpdate,
)
from backend.security import require_role

router = APIRouter(prefix="/api/jobs", tags=["Jobs & AI Recommendations"])


def _get_company_for_user(db: Session, user_id: int) -> CompanyProfile:
    company = (
        db.query(CompanyProfile)
        .filter(CompanyProfile.user_id == user_id)
        .first()
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found.",
        )
    return company


def _get_employee_for_user(db: Session, user_id: int) -> EmployeeProfile:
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


def _get_owned_job_or_403(
    db: Session, job_id: int, company_id: int
) -> JobPost:
    job = (
        db.query(JobPost)
        .options(joinedload(JobPost.company))
        .filter(JobPost.job_id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )
    if job.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to modify this job post.",
        )
    return job


def _filter_jobs_query(
    db: Session,
    q: str | None = None,
    location: str | None = None,
    job_type: JobType | None = None,
    salary_min: float | None = None,
    salary_max: float | None = None,
    skill: str | None = None,
    job_status: JobStatus | None = JobStatus.OPEN,
    sort_by: Literal["recent", "trending", "salary_desc"] = "recent",
) -> list[JobPost]:
    query = (
        db.query(JobPost)
        .join(CompanyProfile, JobPost.company_id == CompanyProfile.company_id)
        .join(User, CompanyProfile.user_id == User.user_id)
        .options(joinedload(JobPost.company))
        .filter(User.account_status == AccountStatus.ACTIVE)
    )

    if job_status is not None:
        query = query.filter(JobPost.status == job_status)

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                JobPost.title.ilike(term),
                JobPost.description.ilike(term),
                JobPost.qualifications.ilike(term),
                CompanyProfile.company_name.ilike(term),
            )
        )

    if location:
        query = query.filter(JobPost.location.ilike(f"%{location.strip()}%"))

    if job_type is not None:
        query = query.filter(JobPost.job_type == job_type)

    if salary_min is not None:
        query = query.filter(
            or_(
                JobPost.salary_max >= salary_min,
                JobPost.salary_min >= salary_min,
            )
        )

    if salary_max is not None:
        query = query.filter(
            or_(
                JobPost.salary_min <= salary_max,
                JobPost.salary_max <= salary_max,
            )
        )

    if sort_by == "trending":
        query = query.order_by(JobPost.views_count.desc(), JobPost.created_at.desc())
    elif sort_by == "salary_desc":
        query = query.order_by(JobPost.salary_max.desc(), JobPost.salary_min.desc())
    else:
        query = query.order_by(JobPost.created_at.desc(), JobPost.job_id.desc())

    jobs = query.all()

    if skill:
        target = skill.strip().lower()
        jobs = [
            job
            for job in jobs
            if any(target in str(s).lower() for s in (job.required_skills or []))
        ]

    return jobs


def _fallback_job_match(employee_data: dict, job_data: dict) -> dict:
    """Deterministic skill/location/salary fallback when Gemini API is unavailable."""
    emp_skills = {str(s).strip().lower() for s in employee_data.get("skills", []) if s}
    req_skills = [str(s).strip() for s in job_data.get("required_skills", []) if s]
    missing = [s for s in req_skills if s.lower() not in emp_skills]

    if req_skills:
        skill_ratio = (len(req_skills) - len(missing)) / len(req_skills)
    else:
        skill_ratio = 1.0

    score = skill_ratio * 70.0

    pref_loc = str(employee_data.get("preferred_location") or "").strip().lower()
    job_loc = str(job_data.get("location") or "").strip().lower()
    if pref_loc and job_loc and (pref_loc in job_loc or job_loc in pref_loc or "remote" in job_loc):
        score += 15.0

    expected_sal = employee_data.get("expected_salary")
    sal_max = job_data.get("salary_max")
    if expected_sal is None or sal_max is None or float(sal_max) >= float(expected_sal):
        score += 15.0

    score = round(max(0.0, min(100.0, score)), 2)
    explanation = (
        f"Matched {len(req_skills) - len(missing)} of {len(req_skills)} required skills"
        + (f"; missing {', '.join(missing[:3])}." if missing else ".")
    )
    return {
        "match_score": score,
        "match_explanation": explanation,
        "missing_skills": missing,
    }


def _evaluate_and_store_job_match(
    db: Session,
    employee: EmployeeProfile,
    job: JobPost,
    refresh: bool = False,
) -> AIMatch:
    """Evaluate compatibility with Gemini AI (`evaluate_job_match`) and persist AIMatch."""
    existing = (
        db.query(AIMatch)
        .filter(
            AIMatch.employee_id == employee.employee_id,
            AIMatch.job_id == job.job_id,
        )
        .first()
    )
    if existing is not None and not refresh:
        return existing

    quiz = employee.quiz
    combined_skills: list[str] = []
    seen: set[str] = set()
    for skill in [*(employee.skills or []), *((quiz.tech_nontech_skills if quiz else []) or [])]:
        text = str(skill).strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            combined_skills.append(text)

    employee_data = {
        "headline": employee.headline,
        "location": employee.location,
        "skills": combined_skills,
        "education": employee.education or [],
        "experience": employee.experience or [],
        "qualifications": quiz.qualifications if quiz else None,
        "certifications": quiz.certifications if quiz else [],
        "work_experience_years": quiz.work_experience_years if quiz else 0.0,
        "areas_of_interest": quiz.areas_of_interest if quiz else [],
        "preferred_role": quiz.preferred_role if quiz else None,
        "expected_salary": quiz.expected_salary if quiz else None,
        "preferred_location": quiz.preferred_location if quiz else employee.location,
    }
    job_data = {
        "job_id": job.job_id,
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills or [],
        "qualifications": job.qualifications,
        "job_type": job.job_type.value,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "location": job.location,
        "company_name": job.company.company_name if job.company else None,
    }

    settings = get_settings()
    ai_result: dict | None = None
    if settings.is_gemini_configured:
        try:
            from backend.services.gemini_ai import evaluate_job_match

            ai_result = evaluate_job_match(employee_data, job_data)
        except Exception:
            ai_result = None

    if not ai_result:
        ai_result = _fallback_job_match(employee_data, job_data)

    raw_score = float(ai_result.get("match_score", 0.0))
    clamped_score = round(max(0.0, min(100.0, raw_score)), 2)
    explanation = str(
        ai_result.get("match_explanation") or "Compatibility evaluated."
    ).strip()
    missing_skills = [
        str(s).strip()
        for s in (ai_result.get("missing_skills") or [])
        if str(s).strip()
    ]

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    if existing is None:
        existing = AIMatch(
            employee_id=employee.employee_id,
            job_id=job.job_id,
            match_score=clamped_score,
            match_explanation=explanation,
            missing_skills=missing_skills,
            computed_at=now_utc,
        )
    else:
        existing.match_score = clamped_score
        existing.match_explanation = explanation
        existing.missing_skills = missing_skills
        existing.computed_at = now_utc

    db.add(existing)
    db.commit()
    db.refresh(existing)
    return existing


@router.post("", response_model=JobPostOut, status_code=status.HTTP_201_CREATED)
def create_job_post(
    payload: JobPostCreate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> JobPostOut:
    """Create a new job posting for the authenticated Company (FR-16)."""
    company = _get_company_for_user(db, current_user.user_id)
    job = JobPost(
        company_id=company.company_id,
        title=payload.title,
        description=payload.description,
        required_skills=payload.required_skills,
        qualifications=payload.qualifications,
        job_type=payload.job_type,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        location=payload.location,
        vacancies=payload.vacancies,
        status=payload.status,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return JobPostOut.model_validate(job)


@router.get("/me", response_model=list[JobPostOut])
def list_my_company_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> list[JobPostOut]:
    """List all job posts created by the authenticated Company."""
    company = _get_company_for_user(db, current_user.user_id)
    query = (
        db.query(JobPost)
        .options(joinedload(JobPost.company))
        .filter(JobPost.company_id == company.company_id)
    )
    if status_filter is not None:
        query = query.filter(JobPost.status == status_filter)
    jobs = query.order_by(JobPost.created_at.desc(), JobPost.job_id.desc()).all()
    return [JobPostOut.model_validate(j) for j in jobs]


@router.get("/recommendations", response_model=list[JobRecommendationOut])
def get_ai_job_recommendations(
    location: str | None = Query(default=None, min_length=1, max_length=120),
    job_type: JobType | None = Query(default=None),
    salary_min: float | None = Query(default=None, ge=0.0),
    salary_max: float | None = Query(default=None, ge=0.0),
    skill: str | None = Query(default=None, min_length=1, max_length=80),
    refresh: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> list[JobRecommendationOut]:
    """
    Generate personalized AI Job Recommendations for the authenticated Employee
    using `evaluate_job_match`, with optional location, salary, and job_type filters.
    """
    employee = _get_employee_for_user(db, current_user.user_id)
    open_jobs = _filter_jobs_query(
        db=db,
        location=location,
        job_type=job_type,
        salary_min=salary_min,
        salary_max=salary_max,
        skill=skill,
        job_status=JobStatus.OPEN,
        sort_by="recent",
    )

    recommendations: list[JobRecommendationOut] = []
    for job in open_jobs[:limit]:
        ai_match = _evaluate_and_store_job_match(
            db=db,
            employee=employee,
            job=job,
            refresh=refresh,
        )
        recommendations.append(
            JobRecommendationOut(
                job=JobPostOut.model_validate(job),
                match_score=ai_match.match_score,
                match_explanation=ai_match.match_explanation,
                missing_skills=ai_match.missing_skills or [],
                computed_at=ai_match.computed_at,
            )
        )

    recommendations.sort(key=lambda item: item.match_score, reverse=True)
    return recommendations


@router.get("/saved", response_model=list[JobPostOut])
def list_saved_jobs(
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> list[JobPostOut]:
    """List jobs bookmarked by the authenticated Employee."""
    employee = _get_employee_for_user(db, current_user.user_id)
    rows = (
        db.query(JobPost)
        .join(SavedJob, SavedJob.job_id == JobPost.job_id)
        .options(joinedload(JobPost.company))
        .filter(SavedJob.employee_id == employee.employee_id)
        .order_by(SavedJob.saved_at.desc())
        .all()
    )
    return [JobPostOut.model_validate(job) for job in rows]


@router.get("", response_model=list[JobPostOut])
def search_jobs(
    q: str | None = Query(default=None, min_length=1, max_length=120),
    location: str | None = Query(default=None, min_length=1, max_length=120),
    job_type: JobType | None = Query(default=None),
    salary_min: float | None = Query(default=None, ge=0.0),
    salary_max: float | None = Query(default=None, ge=0.0),
    skill: str | None = Query(default=None, min_length=1, max_length=80),
    include_closed: bool = Query(default=False),
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    sort_by: Literal["recent", "trending", "salary_desc"] = Query(default="recent"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[JobPostOut]:
    """Search and filter job listings (defaults to Open jobs)."""
    effective_status = (
        status_filter
        if status_filter is not None
        else (None if include_closed else JobStatus.OPEN)
    )
    jobs = _filter_jobs_query(
        db=db,
        q=q,
        location=location,
        job_type=job_type,
        salary_min=salary_min,
        salary_max=salary_max,
        skill=skill,
        job_status=effective_status,
        sort_by=sort_by,
    )
    return [JobPostOut.model_validate(j) for j in jobs[offset : offset + limit]]


@router.get("/{job_id}", response_model=JobPostOut)
def get_job_detail(
    job_id: int,
    db: Session = Depends(get_db),
) -> JobPostOut:
    """Fetch a single job post and increment views_count."""
    job = (
        db.query(JobPost)
        .options(joinedload(JobPost.company))
        .filter(JobPost.job_id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )

    job.views_count = (job.views_count or 0) + 1
    db.add(job)
    db.commit()
    db.refresh(job)
    return JobPostOut.model_validate(job)


@router.put("/{job_id}", response_model=JobPostOut)
@router.patch("/{job_id}", response_model=JobPostOut)
def update_job_post(
    job_id: int,
    payload: JobPostUpdate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> JobPostOut:
    """Update a job posting owned by the authenticated Company."""
    company = _get_company_for_user(db, current_user.user_id)
    job = _get_owned_job_or_403(db, job_id, company.company_id)

    updates = payload.model_dump(exclude_unset=True)
    new_min = updates.get("salary_min", job.salary_min)
    new_max = updates.get("salary_max", job.salary_max)
    if new_min is not None and new_max is not None and new_max < new_min:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="salary_max must be greater than or equal to salary_min.",
        )

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(job, field, value)

    db.add(job)
    db.commit()
    db.refresh(job)
    return JobPostOut.model_validate(job)


@router.patch("/{job_id}/status", response_model=JobPostOut)
def update_job_status(
    job_id: int,
    payload: JobStatusUpdate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> JobPostOut:
    """Open or Close a job posting (BR-06)."""
    company = _get_company_for_user(db, current_user.user_id)
    job = _get_owned_job_or_403(db, job_id, company.company_id)
    job.status = payload.status
    db.add(job)
    db.commit()
    db.refresh(job)
    return JobPostOut.model_validate(job)


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job_post(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Delete a job posting owned by the authenticated Company."""
    company = _get_company_for_user(db, current_user.user_id)
    job = _get_owned_job_or_403(db, job_id, company.company_id)
    db.delete(job)
    db.commit()
    return {"message": "Job post deleted."}


@router.post("/{job_id}/match", response_model=JobRecommendationOut)
def compute_job_match_for_job(
    job_id: int,
    refresh: bool = Query(default=True),
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> JobRecommendationOut:
    """Compute AI compatibility score and missing skills for a specific job."""
    employee = _get_employee_for_user(db, current_user.user_id)
    job = (
        db.query(JobPost)
        .options(joinedload(JobPost.company))
        .filter(JobPost.job_id == job_id)
        .first()
    )
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )

    ai_match = _evaluate_and_store_job_match(
        db=db,
        employee=employee,
        job=job,
        refresh=refresh,
    )
    return JobRecommendationOut(
        job=JobPostOut.model_validate(job),
        match_score=ai_match.match_score,
        match_explanation=ai_match.match_explanation,
        missing_skills=ai_match.missing_skills or [],
        computed_at=ai_match.computed_at,
    )


@router.post("/{job_id}/save", status_code=status.HTTP_201_CREATED)
def save_job_bookmark(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    """Bookmark a job post for the authenticated Employee."""
    employee = _get_employee_for_user(db, current_user.user_id)
    job = db.query(JobPost).filter(JobPost.job_id == job_id).first()
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job post not found.",
        )

    existing = (
        db.query(SavedJob)
        .filter(
            SavedJob.employee_id == employee.employee_id,
            SavedJob.job_id == job_id,
        )
        .first()
    )
    if existing is None:
        db.add(SavedJob(employee_id=employee.employee_id, job_id=job_id))
        db.commit()
    return {"message": "Job saved.", "job_id": job_id}


@router.delete("/{job_id}/save")
def unsave_job_bookmark(
    job_id: int,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    """Remove a job bookmark for the authenticated Employee."""
    employee = _get_employee_for_user(db, current_user.user_id)
    saved = (
        db.query(SavedJob)
        .filter(
            SavedJob.employee_id == employee.employee_id,
            SavedJob.job_id == job_id,
        )
        .first()
    )
    if saved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved job not found.",
        )
    db.delete(saved)
    db.commit()
    return {"message": "Job removed from saved list.", "job_id": job_id}
