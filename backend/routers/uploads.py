"""Verification document and AI resume upload routes."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import EmployeeProfile, User, UserRole
from backend.schemas.profile import EmployeeProfileOut
from backend.security import require_role
from backend.services.profile_service import (
    apply_parsed_resume_to_profile,
    calculate_profile_completion_score,
)
from backend.services.verification_service import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    ALLOWED_RESUME_EXTENSIONS,
    get_mime_type_for_path,
    save_uploaded_file,
    save_uploaded_file_with_bytes,
)

router = APIRouter(prefix="/api/uploads", tags=["Uploads"])


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_verification_document(
    file: UploadFile = File(...),
) -> dict[str, str | int]:
    """Upload a verification document (PDF/PNG/JPG) and return its file_url."""
    file_url, size_bytes = await save_uploaded_file(
        upload_file=file,
        subdir="documents",
        allowed_extensions=ALLOWED_DOCUMENT_EXTENSIONS,
    )
    return {
        "file_url": file_url,
        "filename": file.filename or "document",
        "size_bytes": size_bytes,
    }


@router.post(
    "/resume",
    response_model=EmployeeProfileOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_and_parse_resume(
    file: UploadFile = File(...),
    overwrite_existing: bool = Query(default=False),
    current_user: User = Depends(require_role(UserRole.EMPLOYEE)),
    db: Session = Depends(get_db),
) -> EmployeeProfileOut:
    """
    Upload a resume PDF for the authenticated Employee, parse it via Gemini AI
    (`parse_resume_pdf`), auto-fill EmployeeProfile, and update profile_completion_score.
    """
    profile = (
        db.query(EmployeeProfile)
        .options(joinedload(EmployeeProfile.quiz))
        .filter(EmployeeProfile.user_id == current_user.user_id)
        .first()
    )
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found.",
        )

    file_url, _size, file_bytes = await save_uploaded_file_with_bytes(
        upload_file=file,
        subdir="resumes",
        allowed_extensions=ALLOWED_RESUME_EXTENSIONS,
    )
    profile.resume_url = file_url
    mime_type = get_mime_type_for_path(file.filename or file_url)

    if mime_type == "application/pdf":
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
