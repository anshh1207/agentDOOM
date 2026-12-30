"""Company verification document validation, AI pre-screening, and file storage helpers."""

import calendar
from datetime import date
from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from backend.config import get_settings
from backend.models import CompanyProfile

ALLOWED_DOCUMENT_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}

_EXTENSION_TO_MIME = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def get_mime_type_for_path(filename_or_url: str) -> str:
    """Infer MIME type from file extension, defaulting to application/pdf."""
    ext = Path(filename_or_url).suffix.lower()
    return _EXTENSION_TO_MIME.get(ext, "application/pdf")


def add_months(start_date: date, months: int) -> date:
    """Return a calendar date `months` ahead of `start_date`."""
    month_index = start_date.month - 1 + months
    year = start_date.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def evaluate_document_validity(
    expiry_date: date | None,
    min_months: int | None = None,
    reference_date: date | None = None,
) -> tuple[bool, str]:
    """
    Evaluate whether a company verification license meets minimum validity.

    Per BR-02 / FR-09, licenses valid for less than 18 months (or missing/expired)
    are flagged for Admin review.
    """
    settings = get_settings()
    required_months = (
        min_months if min_months is not None else settings.LICENSE_MIN_VALIDITY_MONTHS
    )
    today = reference_date or date.today()
    min_valid_date = add_months(today, required_months)

    if expiry_date is None:
        return (
            True,
            "FLAGGED: No license expiry date provided; requires Admin review.",
        )
    if expiry_date < today:
        return (
            True,
            f"FLAGGED: License expired on {expiry_date.isoformat()}; requires Admin review.",
        )
    if expiry_date < min_valid_date:
        return (
            True,
            (
                f"FLAGGED: License validity is under {required_months} months "
                f"(expires {expiry_date.isoformat()}, threshold {min_valid_date.isoformat()}); "
                "requires Admin review."
            ),
        )
    return (
        False,
        (
            f"Validity check passed (>= {required_months} months, "
            f"expires {expiry_date.isoformat()}). Pending Admin verification."
        ),
    )


def resolve_uploaded_file_path(file_url: str) -> Path | None:
    """Safely resolve a `/uploads/...` URL to a file inside UPLOAD_DIR if it exists."""
    if not file_url or not file_url.startswith("/uploads/"):
        return None
    settings = get_settings()
    upload_root = settings.UPLOAD_DIR.resolve()
    rel = file_url[len("/uploads/"):].lstrip("/\\")
    candidate = (upload_root / rel).resolve()
    try:
        candidate.relative_to(upload_root)
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


def build_company_quiz_context(company: CompanyProfile) -> dict:
    """Build structured company & quiz context passed to Gemini document verification."""
    quiz = getattr(company, "quiz", None)
    return {
        "company_name": company.company_name,
        "industry": company.industry,
        "company_size": company.company_size,
        "website": company.website,
        "is_startup": company.is_startup,
        "registration_info": quiz.registration_info if quiz else None,
        "available_positions": quiz.available_positions if quiz else [],
        "required_skills": quiz.required_skills if quiz else [],
        "vacancy_count": quiz.vacancy_count if quiz else None,
        "salary_offered_range": quiz.salary_offered_range if quiz else None,
    }


def prescreen_company_document(
    file_bytes: bytes | None,
    mime_type: str,
    company: CompanyProfile,
    submitted_expiry_date: date | None = None,
) -> tuple[bool, str, dict | None]:
    """
    Pre-screen a company verification document using Gemini AI + deterministic 18-month check.

    Falls back gracefully to date-based `evaluate_document_validity` if file bytes are
    absent, Gemini is unconfigured, or the Gemini API call fails.
    """
    settings = get_settings()

    if file_bytes and settings.is_gemini_configured:
        try:
            from backend.services.gemini_ai import verify_company_document

            ai_result = verify_company_document(
                file_bytes=file_bytes,
                mime_type=mime_type,
                company_quiz=build_company_quiz_context(company),
            )
            ai_valid_18m = bool(ai_result.get("is_valid_18_months", True))
            rec_badge = ai_result.get("recommended_badge", "None")
            entity = ai_result.get("extracted_company_name", "Unknown")
            reg_no = ai_result.get("registration_number") or "N/A"
            admin_notes = ai_result.get("admin_notes", "")

            effective_expiry = submitted_expiry_date
            if effective_expiry is None and ai_result.get("expiry_date"):
                try:
                    effective_expiry = date.fromisoformat(str(ai_result["expiry_date"]))
                except ValueError:
                    effective_expiry = None

            date_flagged = False
            if effective_expiry is not None:
                date_flagged, _ = evaluate_document_validity(effective_expiry)

            flagged = date_flagged or (not ai_valid_18m)
            prefix = "FLAGGED: " if flagged else ""
            formatted_notes = (
                f"{prefix}AI Pre-Screen [Recommended: {rec_badge}] | "
                f"Entity: {entity} | Reg#: {reg_no} | "
                f"Valid>=18m: {not flagged} | {admin_notes}"
            ).strip()
            return flagged, formatted_notes, ai_result
        except Exception:
            pass

    flagged, note = evaluate_document_validity(submitted_expiry_date)
    return flagged, note, None


async def save_uploaded_file_with_bytes(
    upload_file: UploadFile,
    subdir: str,
    allowed_extensions: set[str],
) -> tuple[str, int, bytes]:
    """Validate, persist, and return (file_url, size_bytes, content_bytes)."""
    settings = get_settings()
    original_name = Path(upload_file.filename or "").name
    ext = Path(original_name).suffix.lower()

    if not ext or ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed: {allowed_str}.",
        )

    content = await upload_file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_BYTES} bytes.",
        )

    target_dir = settings.UPLOAD_DIR / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = target_dir / stored_filename
    target_path.write_bytes(content)

    return f"/uploads/{subdir}/{stored_filename}", size_bytes, content


async def save_uploaded_file(
    upload_file: UploadFile,
    subdir: str,
    allowed_extensions: set[str],
) -> tuple[str, int]:
    """Validate and persist an uploaded file into UPLOAD_DIR/<subdir>."""
    file_url, size_bytes, _content = await save_uploaded_file_with_bytes(
        upload_file=upload_file,
        subdir=subdir,
        allowed_extensions=allowed_extensions,
    )
    return file_url, size_bytes
