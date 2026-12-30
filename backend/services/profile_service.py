"""Profile completion score, AI resume auto-fill, and daily activity streak helpers."""

from datetime import date, timedelta

from backend.config import get_settings
from backend.models import EmployeeProfile, EmployeeQuiz, User


def calculate_profile_completion_score(
    profile: EmployeeProfile,
    quiz: EmployeeQuiz | None = None,
) -> int:
    """
    Calculate an Employee's profile_completion_score (0-100).

    Weight distribution (total = 100):
    - Employee Assessment Quiz completed: 20
    - Headline provided: 10
    - Location provided: 10
    - Education entries (>= 1): 15
    - Skills entries (>= 1): 15
    - Experience entries (>= 1): 15
    - Resume uploaded/URL provided: 15
    """
    effective_quiz = quiz if quiz is not None else getattr(profile, "quiz", None)
    score = 0

    if effective_quiz is not None:
        score += 20
    if isinstance(profile.headline, str) and profile.headline.strip():
        score += 10
    if isinstance(profile.location, str) and profile.location.strip():
        score += 10
    if isinstance(profile.education, list) and len(profile.education) > 0:
        score += 15
    if isinstance(profile.skills, list) and len(profile.skills) > 0:
        score += 15
    if isinstance(profile.experience, list) and len(profile.experience) > 0:
        score += 15
    if isinstance(profile.resume_url, str) and profile.resume_url.strip():
        score += 15

    return max(0, min(100, score))


def _merge_unique_strings(existing: list, incoming: list) -> list[str]:
    """Merge string lists case-insensitively while preserving existing order."""
    merged: list[str] = []
    seen: set[str] = set()
    for item in [*(existing or []), *(incoming or [])]:
        text = str(item).strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            merged.append(text)
    return merged


def apply_parsed_resume_to_profile(
    profile: EmployeeProfile,
    file_bytes: bytes,
    mime_type: str = "application/pdf",
    overwrite_existing: bool = False,
) -> dict | None:
    """
    Parse an uploaded PDF resume via Gemini AI, auto-fill EmployeeProfile fields,
    and recalculate profile_completion_score.
    """
    settings = get_settings()
    parsed: dict | None = None

    if mime_type == "application/pdf" and file_bytes and settings.is_gemini_configured:
        try:
            from backend.services.gemini_ai import parse_resume_pdf

            parsed = parse_resume_pdf(file_bytes=file_bytes, mime_type=mime_type)
        except Exception:
            parsed = None

    if parsed:
        profile.extracted_resume_data = parsed

        extracted_headline = parsed.get("headline")
        if isinstance(extracted_headline, str) and extracted_headline.strip():
            if overwrite_existing or not (profile.headline and profile.headline.strip()):
                profile.headline = extracted_headline.strip()[:200]

        extracted_skills = parsed.get("skills")
        if isinstance(extracted_skills, list) and extracted_skills:
            if overwrite_existing:
                profile.skills = _merge_unique_strings([], extracted_skills)
            else:
                profile.skills = _merge_unique_strings(
                    profile.skills or [], extracted_skills
                )

        extracted_education = parsed.get("education")
        if isinstance(extracted_education, list) and extracted_education:
            if overwrite_existing or not profile.education:
                profile.education = extracted_education

        extracted_experience = parsed.get("experience")
        if isinstance(extracted_experience, list) and extracted_experience:
            if overwrite_existing or not profile.experience:
                profile.experience = extracted_experience

    profile.profile_completion_score = calculate_profile_completion_score(
        profile, quiz=getattr(profile, "quiz", None)
    )
    return parsed


def update_daily_activity_streak(
    user: User,
    today: date | None = None,
) -> bool:
    """
    Update user's daily activity_streak and last_active_date.

    Returns True if user fields were modified and require DB persistence.
    """
    current_day = today or date.today()
    last_active = user.last_active_date

    if last_active == current_day:
        if user.activity_streak == 0:
            user.activity_streak = 1
            return True
        return False

    if last_active == current_day - timedelta(days=1):
        user.activity_streak = (user.activity_streak or 0) + 1
    else:
        user.activity_streak = 1

    user.last_active_date = current_day
    return True
