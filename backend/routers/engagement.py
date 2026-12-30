"""Engagement, Feed, Posts, Daily Skill Challenges, Notifications, and Reporting routes (FR-38 to FR-43)."""

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.config import get_settings
from backend.database import get_db
from backend.models import (
    AIMatch,
    AccountStatus,
    DailyChallenge,
    EmployeeProfile,
    JobPost,
    JobStatus,
    Notification,
    Post,
    PostType,
    Report,
    SavedPost,
    User,
    UserRole,
)
from backend.routers.jobs import _evaluate_and_store_job_match, _filter_jobs_query
from backend.schemas.engagement import (
    DailyChallengeOut,
    DailyChallengeSubmit,
    DailyChallengeSubmitOut,
    DailyJobFeedOut,
    NotificationListOut,
    NotificationOut,
    PostCreate,
    PostOut,
    PostUpdate,
    ReportCreate,
    ReportOut,
    SkillImprovementItem,
    SkillImprovementOut,
)
from backend.schemas.jobs import JobPostOut, JobRecommendationOut
from backend.security import require_role

router = APIRouter(prefix="/api/engagement", tags=["Engagement & Feed"])


def _serialize_posts(
    db: Session, posts: list[Post], current_user_id: int
) -> list[PostOut]:
    if not posts:
        return []

    post_ids = [p.post_id for p in posts]
    saved_ids = {
        row.post_id
        for row in db.query(SavedPost)
        .filter(
            SavedPost.user_id == current_user_id,
            SavedPost.post_id.in_(post_ids),
        )
        .all()
    }

    author_ids = {p.author_id for p in posts}
    authors = (
        db.query(User)
        .options(joinedload(User.company_profile))
        .filter(User.user_id.in_(author_ids), User.role != UserRole.ADMIN)
        .all()
    )
    author_map = {a.user_id: a for a in authors}

    result: list[PostOut] = []
    for post in posts:
        author = author_map.get(post.author_id)
        if author is None or author.account_status != AccountStatus.ACTIVE:
            continue
        comp = getattr(author, "company_profile", None)
        result.append(
            PostOut(
                post_id=post.post_id,
                author_id=post.author_id,
                post_type=post.post_type,
                content=post.content,
                media_url=post.media_url,
                created_at=post.created_at,
                author_name=author.name,
                author_role=author.role,
                company_name=comp.company_name if comp else None,
                badge_type=comp.badge_type if comp else None,
                is_saved=post.post_id in saved_ids,
            )
        )
    return result


def _fallback_daily_challenge(skills: list[str], areas: list[str]) -> dict:
    topic = (skills + areas or ["Software Engineering"])[0]
    return {
        "skill_topic": topic,
        "question": (
            f"When designing a production workflow involving {topic}, which practice "
            "most effectively ensures reliability and maintainability?"
        ),
        "options": [
            "Automated tests with explicit input validation",
            "Skipping error handling to reduce code size",
            "Hardcoding environment credentials in source files",
            "Disabling database constraints in production",
        ],
        "correct_answer": "Automated tests with explicit input validation",
    }


def _create_daily_challenge_for_employee(
    db: Session, current_user: User
) -> DailyChallenge:
    profile = (
        db.query(EmployeeProfile)
        .options(joinedload(EmployeeProfile.quiz))
        .filter(EmployeeProfile.user_id == current_user.user_id)
        .first()
    )
    skills: list[str] = []
    areas: list[str] = []
    if profile is not None:
        skills.extend(profile.skills or [])
        if profile.quiz is not None:
            for s in profile.quiz.tech_nontech_skills or []:
                if s not in skills:
                    skills.append(s)
            areas.extend(profile.quiz.areas_of_interest or [])

    settings = get_settings()
    challenge_data: dict | None = None
    if settings.is_gemini_configured:
        try:
            from backend.services.gemini_ai import generate_daily_challenge

            challenge_data = generate_daily_challenge(
                skills=skills,
                areas_of_interest=areas,
            )
        except Exception:
            challenge_data = None

    if not challenge_data:
        challenge_data = _fallback_daily_challenge(skills, areas)

    options = list(challenge_data.get("options") or [])
    correct_answer = str(challenge_data.get("correct_answer") or "")
    if options and correct_answer not in options:
        correct_answer = options[0]

    challenge = DailyChallenge(
        user_id=current_user.user_id,
        skill_topic=str(challenge_data.get("skill_topic") or "General Tech")[:120],
        question=str(challenge_data.get("question") or "Select the best engineering practice."),
        options=options,
        correct_answer=correct_answer,
        is_completed=False,
    )
    db.add(challenge)
    db.commit()
    db.refresh(challenge)
    return challenge


# --- DAILY JOB FEED & TRENDING JOBS (FR-38, FR-39) ---


@router.get("/job-feed", response_model=DailyJobFeedOut)
def get_daily_job_feed(
    limit: int = Query(default=10, ge=1, le=30),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> DailyJobFeedOut:
    """Return newest jobs, trending jobs (by views_count), and AI recommendations."""
    newest = _filter_jobs_query(
        db=db, job_status=JobStatus.OPEN, sort_by="recent"
    )[:limit]
    trending = _filter_jobs_query(
        db=db, job_status=JobStatus.OPEN, sort_by="trending"
    )[:limit]

    recommended_out: list[JobRecommendationOut] = []
    if current_user.role == UserRole.EMPLOYEE:
        employee = (
            db.query(EmployeeProfile)
            .options(joinedload(EmployeeProfile.quiz))
            .filter(EmployeeProfile.user_id == current_user.user_id)
            .first()
        )
        if employee is not None:
            for job in newest:
                ai_match = _evaluate_and_store_job_match(
                    db=db, employee=employee, job=job, refresh=False
                )
                recommended_out.append(
                    JobRecommendationOut(
                        job=JobPostOut.model_validate(job),
                        match_score=ai_match.match_score,
                        match_explanation=ai_match.match_explanation,
                        missing_skills=ai_match.missing_skills or [],
                        computed_at=ai_match.computed_at,
                    )
                )
            recommended_out.sort(key=lambda item: item.match_score, reverse=True)

    return DailyJobFeedOut(
        recommended_jobs=recommended_out,
        newest_jobs=[JobPostOut.model_validate(j) for j in newest],
        trending_jobs=[JobPostOut.model_validate(j) for j in trending],
    )


@router.get("/trending-jobs", response_model=list[JobPostOut])
def get_trending_jobs(
    limit: int = Query(default=10, ge=1, le=50),
    _current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[JobPostOut]:
    """Return Open jobs ordered by views_count descending."""
    trending = _filter_jobs_query(
        db=db, job_status=JobStatus.OPEN, sort_by="trending"
    )[:limit]
    return [JobPostOut.model_validate(j) for j in trending]


# --- POSTS CRUD & SAVED POSTS (FR-41, FR-42) ---


@router.post("/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> PostOut:
    """Create a Company_Update (Administration) or Employee_Post (Employee)."""
    expected_type = (
        PostType.COMPANY_UPDATE
        if current_user.role == UserRole.ADMINISTRATION
        else PostType.EMPLOYEE_POST
    )
    if payload.post_type is not None and payload.post_type != expected_type:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"{current_user.role.value} accounts can only create '{expected_type.value}' posts.",
        )

    post = Post(
        author_id=current_user.user_id,
        post_type=expected_type,
        content=payload.content,
        media_url=payload.media_url.strip() if payload.media_url else None,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _serialize_posts(db, [post], current_user.user_id)[0]


@router.get("/posts/saved", response_model=list[PostOut])
def list_saved_posts(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[PostOut]:
    """List posts bookmarked by the authenticated user."""
    posts = (
        db.query(Post)
        .join(SavedPost, SavedPost.post_id == Post.post_id)
        .join(User, Post.author_id == User.user_id)
        .filter(
            SavedPost.user_id == current_user.user_id,
            User.role != UserRole.ADMIN,
            User.account_status == AccountStatus.ACTIVE,
        )
        .order_by(SavedPost.saved_at.desc())
        .all()
    )
    return _serialize_posts(db, posts, current_user.user_id)


@router.get("/posts", response_model=list[PostOut])
def list_feed_posts(
    post_type: PostType | None = Query(default=None),
    author_id: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, min_length=1, max_length=120),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> list[PostOut]:
    """List feed posts strictly excluding hidden Admin accounts."""
    query = (
        db.query(Post)
        .join(User, Post.author_id == User.user_id)
        .filter(
            User.role != UserRole.ADMIN,
            User.account_status == AccountStatus.ACTIVE,
        )
    )
    if post_type is not None:
        query = query.filter(Post.post_type == post_type)
    if author_id is not None:
        query = query.filter(Post.author_id == author_id)
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(Post.content.ilike(term), User.name.ilike(term))
        )

    posts = (
        query.order_by(Post.created_at.desc(), Post.post_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return _serialize_posts(db, posts, current_user.user_id)


@router.get("/posts/{post_id}", response_model=PostOut)
def get_post_detail(
    post_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> PostOut:
    """View a single feed post."""
    post = (
        db.query(Post)
        .join(User, Post.author_id == User.user_id)
        .filter(
            Post.post_id == post_id,
            User.role != UserRole.ADMIN,
            User.account_status == AccountStatus.ACTIVE,
        )
        .first()
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    return _serialize_posts(db, [post], current_user.user_id)[0]


@router.put("/posts/{post_id}", response_model=PostOut)
@router.patch("/posts/{post_id}", response_model=PostOut)
def update_post(
    post_id: int,
    payload: PostUpdate,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> PostOut:
    """Update a post owned by the authenticated user."""
    post = db.query(Post).filter(Post.post_id == post_id).first()
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    if post.author_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this post.",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "media_url" and isinstance(value, str):
            value = value.strip() or None
        setattr(post, field, value)

    db.add(post)
    db.commit()
    db.refresh(post)
    return _serialize_posts(db, [post], current_user.user_id)[0]


@router.delete("/posts/{post_id}")
def delete_post(
    post_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Delete a post owned by the authenticated user."""
    post = db.query(Post).filter(Post.post_id == post_id).first()
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )
    if post.author_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this post.",
        )

    db.delete(post)
    db.commit()
    return {"message": "Post deleted."}


@router.post("/posts/{post_id}/save", status_code=status.HTTP_201_CREATED)
def save_post_bookmark(
    post_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    """Bookmark a feed post."""
    post = (
        db.query(Post)
        .join(User, Post.author_id == User.user_id)
        .filter(
            Post.post_id == post_id,
            User.role != UserRole.ADMIN,
            User.account_status == AccountStatus.ACTIVE,
        )
        .first()
    )
    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        )

    existing = (
        db.query(SavedPost)
        .filter(
            SavedPost.user_id == current_user.user_id,
            SavedPost.post_id == post_id,
        )
        .first()
    )
    if existing is None:
        db.add(SavedPost(user_id=current_user.user_id, post_id=post_id))
        db.commit()
    return {"message": "Post saved.", "post_id": post_id}


@router.delete("/posts/{post_id}/save")
def unsave_post_bookmark(
    post_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    """Remove a post bookmark."""
    saved = (
        db.query(SavedPost)
        .filter(
            SavedPost.user_id == current_user.user_id,
            SavedPost.post_id == post_id,
        )
        .first()
    )
    if saved is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved post not found.",
        )
    db.delete(saved)
    db.commit()
    return {"message": "Post removed from saved list.", "post_id": post_id}


# --- DAILY SKILL CHALLENGES & SKILL IMPROVEMENT (FR-40, BR-08) ---


@router.get("/daily-challenge", response_model=DailyChallengeOut)
def get_or_create_daily_challenge(
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> DailyChallengeOut:
    """Return an active Daily Skill Challenge or generate one via Gemini AI."""
    challenge = (
        db.query(DailyChallenge)
        .filter(
            DailyChallenge.user_id == current_user.user_id,
            DailyChallenge.is_completed.is_(False),
        )
        .order_by(DailyChallenge.challenge_id.desc())
        .first()
    )
    if challenge is None:
        challenge = _create_daily_challenge_for_employee(db, current_user)
    return DailyChallengeOut.model_validate(challenge)


@router.post(
    "/daily-challenge/generate",
    response_model=DailyChallengeOut,
    status_code=status.HTTP_201_CREATED,
)
def generate_new_daily_challenge(
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> DailyChallengeOut:
    """Explicitly generate a fresh Daily Skill Challenge using `generate_daily_challenge`."""
    challenge = _create_daily_challenge_for_employee(db, current_user)
    return DailyChallengeOut.model_validate(challenge)


@router.post(
    "/daily-challenge/{challenge_id}/submit",
    response_model=DailyChallengeSubmitOut,
)
def submit_daily_challenge_answer(
    challenge_id: int,
    payload: DailyChallengeSubmit,
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> DailyChallengeSubmitOut:
    """Submit an answer to a Daily Skill Challenge and increment activity_streak."""
    challenge = (
        db.query(DailyChallenge)
        .filter(DailyChallenge.challenge_id == challenge_id)
        .first()
    )
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Daily challenge not found.",
        )
    if challenge.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to submit this challenge.",
        )
    if challenge.is_completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This daily challenge has already been completed.",
        )

    selected = payload.selected_answer.strip()
    is_correct = selected.lower() == challenge.correct_answer.strip().lower()
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    challenge.is_completed = True
    challenge.completed_at = now_utc
    current_user.activity_streak = (current_user.activity_streak or 0) + 1
    current_user.last_active_date = date.today()

    db.add(challenge)
    db.add(current_user)
    db.commit()
    db.refresh(challenge)
    db.refresh(current_user)

    return DailyChallengeSubmitOut(
        challenge_id=challenge.challenge_id,
        skill_topic=challenge.skill_topic,
        is_correct=is_correct,
        selected_answer=selected,
        correct_answer=challenge.correct_answer,
        activity_streak=current_user.activity_streak,
        completed_at=challenge.completed_at,
    )


@router.get("/skill-improvement", response_model=SkillImprovementOut)
def get_skill_improvement_suggestions(
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> SkillImprovementOut:
    """Surface aggregated missing_skills from AIMatch records for Skill Improvement."""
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

    matches = (
        db.query(AIMatch, JobPost)
        .join(JobPost, AIMatch.job_id == JobPost.job_id)
        .filter(AIMatch.employee_id == employee.employee_id)
        .all()
    )

    skill_counts: dict[str, int] = {}
    skill_display: dict[str, str] = {}
    skill_jobs: dict[str, list[str]] = {}

    for match, job in matches:
        for raw_skill in match.missing_skills or []:
            text = str(raw_skill).strip()
            if not text:
                continue
            key = text.lower()
            skill_display.setdefault(key, text)
            skill_counts[key] = skill_counts.get(key, 0) + 1
            titles = skill_jobs.setdefault(key, [])
            if job.title not in titles:
                titles.append(job.title)

    items = [
        SkillImprovementItem(
            skill=skill_display[key],
            frequency=count,
            related_job_titles=skill_jobs[key],
        )
        for key, count in sorted(
            skill_counts.items(), key=lambda kv: (-kv[1], kv[0])
        )
    ]

    return SkillImprovementOut(
        total_matches_analyzed=len(matches),
        missing_skills=items,
    )


# --- NOTIFICATIONS (FR-42, FR-43) ---


@router.get("/notifications", response_model=NotificationListOut)
def list_my_notifications(
    unread_only: bool = Query(default=False),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> NotificationListOut:
    """List notifications for the authenticated user alongside unread count."""
    unread_count = (
        db.query(Notification)
        .filter(
            Notification.user_id == current_user.user_id,
            Notification.is_read.is_(False),
        )
        .count()
    )
    query = db.query(Notification).filter(
        Notification.user_id == current_user.user_id
    )
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))

    rows = (
        query.order_by(Notification.created_at.desc(), Notification.notification_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return NotificationListOut(
        unread_count=unread_count,
        notifications=[NotificationOut.model_validate(n) for n in rows],
    )


@router.patch(
    "/notifications/{notification_id}/read",
    response_model=NotificationOut,
)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> NotificationOut:
    """Mark a specific notification as read."""
    notif = (
        db.query(Notification)
        .filter(Notification.notification_id == notification_id)
        .first()
    )
    if notif is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    if notif.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this notification.",
        )
    if not notif.is_read:
        notif.is_read = True
        db.add(notif)
        db.commit()
        db.refresh(notif)
    return NotificationOut.model_validate(notif)


@router.patch("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Mark all unread notifications for the authenticated user as read."""
    updated = (
        db.query(Notification)
        .filter(
            Notification.user_id == current_user.user_id,
            Notification.is_read.is_(False),
        )
        .update({Notification.is_read: True}, synchronize_session=False)
    )
    db.commit()
    return {"marked_read_count": updated}


# --- USER REPORTING (FR-45) ---


@router.post(
    "/reports",
    response_model=ReportOut,
    status_code=status.HTTP_201_CREATED,
)
def report_user_account(
    payload: ReportCreate,
    current_user: User = Depends(
        require_role(UserRole.EMPLOYEE, UserRole.ADMINISTRATION)
    ),
    db: Session = Depends(get_db),
) -> ReportOut:
    """Submit a moderation report against an Employee or Administration user."""
    target = (
        db.query(User)
        .filter(User.user_id == payload.reported_user_id)
        .first()
    )
    if target is None or target.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reported user not found.",
        )
    if target.user_id == current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot report your own account.",
        )

    report = Report(
        reporter_id=current_user.user_id,
        reported_user_id=target.user_id,
        reason=payload.reason,
        status="Open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportOut(
        report_id=report.report_id,
        reporter_id=report.reporter_id,
        reported_user_id=report.reported_user_id,
        reason=report.reason,
        status=report.status,
        created_at=report.created_at,
        reporter_name=current_user.name,
        reported_user_name=target.name,
        reported_user_role=target.role,
    )
