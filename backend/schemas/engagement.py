"""Pydantic v2 schemas for Engagement, Feed, Posts, Daily Challenges, Notifications, and Reports."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.models import BadgeType, PostType, UserRole
from backend.schemas.jobs import JobPostOut, JobRecommendationOut


class PostCreate(BaseModel):
    """Create a Company_Update (Administration) or Employee_Post (Employee)."""

    content: str = Field(..., min_length=1, max_length=5000)
    media_url: str | None = Field(default=None, max_length=500)
    post_type: PostType | None = None

    @field_validator("content")
    @classmethod
    def clean_content(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Post content must not be empty.")
        return cleaned


class PostUpdate(BaseModel):
    """Update an existing post owned by the authenticated user."""

    model_config = ConfigDict(extra="forbid")

    content: str | None = Field(default=None, min_length=1, max_length=5000)
    media_url: str | None = Field(default=None, max_length=500)

    @field_validator("content")
    @classmethod
    def clean_content(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Post content must not be empty.")
        return cleaned


class PostOut(BaseModel):
    """Serialized feed post with author summary and bookmark status."""

    model_config = ConfigDict(from_attributes=True)

    post_id: int
    author_id: int
    post_type: PostType
    content: str
    media_url: str | None
    created_at: datetime
    author_name: str
    author_role: UserRole
    company_name: str | None = None
    badge_type: BadgeType | None = None
    is_saved: bool = False


class DailyJobFeedOut(BaseModel):
    """Daily Job Feed combining newest, trending, and AI-recommended jobs."""

    recommended_jobs: list[JobRecommendationOut]
    newest_jobs: list[JobPostOut]
    trending_jobs: list[JobPostOut]


class DailyChallengeOut(BaseModel):
    """Daily Skill Challenge presented to an Employee (correct_answer withheld)."""

    model_config = ConfigDict(from_attributes=True)

    challenge_id: int
    user_id: int
    skill_topic: str
    question: str
    options: list[str]
    is_completed: bool
    completed_at: datetime | None


class DailyChallengeSubmit(BaseModel):
    """Answer submission for a Daily Skill Challenge."""

    selected_answer: str = Field(..., min_length=1, max_length=255)


class DailyChallengeSubmitOut(BaseModel):
    """Result of submitting a Daily Skill Challenge answer."""

    challenge_id: int
    skill_topic: str
    is_correct: bool
    selected_answer: str
    correct_answer: str
    activity_streak: int
    completed_at: datetime


class SkillImprovementItem(BaseModel):
    """Missing skill surfaced from AIMatch records for upskilling."""

    skill: str
    frequency: int
    related_job_titles: list[str]


class SkillImprovementOut(BaseModel):
    """Aggregated skill improvement suggestions from AIMatch."""

    total_matches_analyzed: int
    missing_skills: list[SkillImprovementItem]


class NotificationOut(BaseModel):
    """Serialized notification item."""

    model_config = ConfigDict(from_attributes=True)

    notification_id: int
    user_id: int
    notification_type: str
    message: str
    is_read: bool
    created_at: datetime


class NotificationListOut(BaseModel):
    """User notifications list with unread count."""

    unread_count: int
    notifications: list[NotificationOut]


class ReportCreate(BaseModel):
    """Report a user account for Admin moderation."""

    reported_user_id: int = Field(..., ge=1)
    reason: str = Field(..., min_length=5, max_length=2000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 5:
            raise ValueError("Reason must be at least 5 characters.")
        return cleaned


class ReportOut(BaseModel):
    """Serialized abuse/moderation report."""

    model_config = ConfigDict(from_attributes=True)

    report_id: int
    reporter_id: int
    reported_user_id: int
    reason: str
    status: str
    created_at: datetime
    reporter_name: str | None = None
    reported_user_name: str | None = None
    reported_user_role: UserRole | None = None
