"""Company (Administration) profile, quiz, document upload, and directory routes."""

from datetime import date

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import (
    AccountStatus,
    BadgeType,
    CompanyDocument,
    CompanyProfile,
    User,
    UserRole,
    VerificationStatus,
)
from backend.schemas.profile import (
    CompanyDocumentOut,
    CompanyProfileOut,
    CompanyProfileUpdate,
    CompanyPublicOut,
)
from backend.schemas.quiz import CompanyQuizCreate
from backend.security import require_role
from backend.services.verification_service import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    get_mime_type_for_path,
    prescreen_company_document,
    save_uploaded_file_with_bytes,
)

router = APIRouter(prefix="/api/companies", tags=["Companies"])


def _get_company_profile_or_404(db: Session, user_id: int) -> CompanyProfile:
    company = (
        db.query(CompanyProfile)
        .options(
            joinedload(CompanyProfile.quiz),
            joinedload(CompanyProfile.documents),
        )
        .filter(CompanyProfile.user_id == user_id)
        .first()
    )
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found.",
        )
    return company


def _to_public_company(comp: CompanyProfile, user: User) -> CompanyPublicOut:
    return CompanyPublicOut(
        company_id=comp.company_id,
        user_id=user.user_id,
        name=user.name,
        role=user.role,
        company_name=comp.company_name,
        website=comp.website,
        industry=comp.industry,
        company_size=comp.company_size,
        description=comp.description,
        is_startup=comp.is_startup,
        badge_type=comp.badge_type,
        verification_status=comp.verification_status,
    )


@router.get("/me", response_model=CompanyProfileOut)
def get_my_company_profile(
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> CompanyProfileOut:
    """Return the authenticated Company's profile, quiz, and verification documents."""
    company = _get_company_profile_or_404(db, current_user.user_id)
    return CompanyProfileOut.model_validate(company)


@router.put("/me", response_model=CompanyProfileOut)
def update_my_company_profile(
    payload: CompanyProfileUpdate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> CompanyProfileOut:
    """Update Company profile fields (self-assigning badges is strictly forbidden)."""
    company = _get_company_profile_or_404(db, current_user.user_id)
    updates = payload.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        current_user.name = updates.pop("name").strip()
        db.add(current_user)
    else:
        updates.pop("name", None)

    for field, value in updates.items():
        setattr(company, field, value)

    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyProfileOut.model_validate(company)


@router.put("/me/quiz", response_model=CompanyProfileOut)
def update_my_company_quiz(
    payload: CompanyQuizCreate,
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> CompanyProfileOut:
    """Update the 9-field Company Assessment Quiz and linked profile fields."""
    company = _get_company_profile_or_404(db, current_user.user_id)
    if company.quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company assessment quiz record not found.",
        )

    company.company_name = payload.company_name
    company.industry = payload.industry
    company.company_size = payload.company_size
    company.website = payload.website

    company.quiz.registration_info = payload.registration_info
    company.quiz.available_positions = payload.available_positions
    company.quiz.required_skills = payload.required_skills
    company.quiz.vacancy_count = payload.vacancy_count
    company.quiz.salary_offered_range = payload.salary_offered_range

    db.add(company)
    db.commit()
    db.refresh(company)
    return CompanyProfileOut.model_validate(company)


@router.post(
    "/me/documents",
    response_model=CompanyDocumentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_company_verification_document(
    document_type: str = Form(..., min_length=2, max_length=100),
    expiry_date: date | None = Form(default=None),
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(UserRole.ADMINISTRATION)),
    db: Session = Depends(get_db),
) -> CompanyDocumentOut:
    """
    Upload a verification document for the authenticated Company.

    Automatically flags licenses valid for < 18 months for Admin review.
    """
    company = _get_company_profile_or_404(db, current_user.user_id)
    file_url, _size, file_bytes = await save_uploaded_file_with_bytes(
        upload_file=file,
        subdir="documents",
        allowed_extensions=ALLOWED_DOCUMENT_EXTENSIONS,
    )
    mime_type = get_mime_type_for_path(file.filename or file_url)
    _is_flagged, note, _ai_result = prescreen_company_document(
        file_bytes=file_bytes,
        mime_type=mime_type,
        company=company,
        submitted_expiry_date=expiry_date,
    )

    doc = CompanyDocument(
        company_id=company.company_id,
        document_type=document_type.strip(),
        file_url=file_url,
        expiry_date=expiry_date,
        ai_verification_notes=note,
        verification_status=VerificationStatus.PENDING,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return CompanyDocumentOut.model_validate(doc)


@router.get("", response_model=list[CompanyPublicOut])
def list_companies(
    q: str | None = Query(default=None, min_length=1, max_length=120),
    industry: str | None = Query(default=None, min_length=1, max_length=120),
    badge_type: BadgeType | None = Query(default=None),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CompanyPublicOut]:
    """List active Company profiles (Admin accounts strictly excluded)."""
    query = (
        db.query(CompanyProfile, User)
        .join(User, CompanyProfile.user_id == User.user_id)
        .filter(
            User.role == UserRole.ADMINISTRATION,
            User.account_status == AccountStatus.ACTIVE,
        )
    )

    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                CompanyProfile.company_name.ilike(term),
                CompanyProfile.description.ilike(term),
                User.name.ilike(term),
            )
        )
    if industry:
        query = query.filter(CompanyProfile.industry.ilike(f"%{industry.strip()}%"))
    if badge_type is not None:
        query = query.filter(CompanyProfile.badge_type == badge_type)

    rows = (
        query.order_by(CompanyProfile.company_id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_to_public_company(comp, user) for comp, user in rows]


@router.get("/{company_id}", response_model=CompanyPublicOut)
def get_company_by_id(
    company_id: int,
    db: Session = Depends(get_db),
) -> CompanyPublicOut:
    """View a public Company profile by ID."""
    row = (
        db.query(CompanyProfile, User)
        .join(User, CompanyProfile.user_id == User.user_id)
        .filter(
            CompanyProfile.company_id == company_id,
            User.role == UserRole.ADMINISTRATION,
            User.account_status == AccountStatus.ACTIVE,
        )
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company profile not found.",
        )
    comp, user = row
    return _to_public_company(comp, user)
