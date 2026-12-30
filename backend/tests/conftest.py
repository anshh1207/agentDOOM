"""Pytest fixtures providing isolated test database and FastAPI TestClient."""

from datetime import date, timedelta
from pathlib import Path
import sys

_ROOT_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.config import get_settings
from backend.database import get_db
from backend.main import create_app
from backend.models import AccountStatus, Base, User, UserRole
from backend.security import hash_password


@pytest.fixture()
def db_session():
    """Create a fresh in-memory SQLite database per test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session, tmp_path: Path):
    """Return a FastAPI TestClient wired to the isolated test DB and upload dir."""
    settings = get_settings()
    original_upload_dir = settings.UPLOAD_DIR
    settings.UPLOAD_DIR = tmp_path / "uploads"
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    app = create_app()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    settings.UPLOAD_DIR = original_upload_dir


@pytest.fixture()
def admin_user(db_session) -> User:
    """Create a hidden Admin user directly in DB."""
    admin = User(
        name="Secret System Admin",
        email="root.admin@agentdoom.internal",
        password_hash=hash_password("SuperAdminPass!2026"),
        role=UserRole.ADMIN,
        account_status=AccountStatus.ACTIVE,
        activity_streak=1,
        last_active_date=date.today(),
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


def valid_employee_payload(email: str = "jane.doe@example.com") -> dict:
    """Return a valid Employee registration payload with all 8 quiz fields."""
    return {
        "name": "Jane Doe",
        "email": email,
        "password": "StrongPassword!123",
        "quiz": {
            "qualifications": "B.Tech Computer Science",
            "tech_nontech_skills": ["Python", "FastAPI", "SQL"],
            "certifications": ["AWS Certified Developer"],
            "work_experience_years": 2.5,
            "areas_of_interest": ["Backend Engineering", "AI Systems"],
            "preferred_role": "Backend Engineer",
            "expected_salary": 120000.0,
            "preferred_location": "Bengaluru",
        },
    }


def valid_administration_payload(
    email: str = "hr@acmecorp.com",
    expiry_days_from_today: int = 730,
) -> dict:
    """Return a valid Administration registration payload with 9 quiz fields & doc."""
    expiry = (date.today() + timedelta(days=expiry_days_from_today)).isoformat()
    return {
        "name": "Acme Hiring Team",
        "email": email,
        "password": "CompanyStrongPass!123",
        "description": "Leading cloud infrastructure company.",
        "is_startup": False,
        "quiz": {
            "company_name": "Acme Cloud Corp",
            "industry": "Cloud Software",
            "company_size": "51-200",
            "website": "https://acmecorp.example.com",
            "registration_info": "CIN-U72900KA2022PTC123456",
            "available_positions": ["Backend Engineer", "DevOps Engineer"],
            "required_skills": ["Python", "PostgreSQL", "Docker"],
            "vacancy_count": 4,
            "salary_offered_range": "15-24 LPA",
        },
        "documents": [
            {
                "document_type": "Incorporation Certificate",
                "file_url": "/uploads/documents/sample-cert.pdf",
                "expiry_date": expiry,
            }
        ],
    }
