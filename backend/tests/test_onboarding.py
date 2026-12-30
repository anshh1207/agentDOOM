"""Tests for Module 2 (FR-07 to FR-10): Quiz-Gated Onboarding & Profile Completion."""

from datetime import date, timedelta

from backend.tests.conftest import (
    valid_administration_payload,
    valid_employee_payload,
)


def test_employee_registration_requires_8_field_quiz(client):
    # Missing quiz completely -> 422
    res_missing = client.post(
        "/api/auth/register/employee",
        json={
            "name": "No Quiz User",
            "email": "noquiz@example.com",
            "password": "StrongPassword!123",
        },
    )
    assert res_missing.status_code == 422

    # Incomplete quiz (missing preferred_location & empty skills) -> 422
    bad_payload = valid_employee_payload("incomplete@example.com")
    bad_payload["quiz"]["tech_nontech_skills"] = []
    del bad_payload["quiz"]["preferred_location"]
    res_incomplete = client.post("/api/auth/register/employee", json=bad_payload)
    assert res_incomplete.status_code == 422


def test_profile_completion_score_automatic_calculation(client):
    # Registration with quiz only -> base score 20
    res = client.post("/api/auth/register/employee", json=valid_employee_payload())
    assert res.status_code == 201
    data = res.json()
    token = data["access_token"]
    assert data["employee_profile"]["profile_completion_score"] == 20
    assert data["employee_profile"]["quiz"]["preferred_role"] == "Backend Engineer"

    # Add headline (+10) and location (+10) -> 40
    upd_1 = client.put(
        "/api/employees/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "headline": "Senior Python & FastAPI Developer",
            "location": "Bengaluru, India",
        },
    )
    assert upd_1.status_code == 200
    assert upd_1.json()["profile_completion_score"] == 40

    # Add education (+15), skills (+15), experience (+15) -> 85
    upd_2 = client.put(
        "/api/employees/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "education": [{"degree": "B.Tech CS", "institution": "NIT"}],
            "skills": ["Python", "FastAPI", "PostgreSQL"],
            "experience": [{"company": "TechLabs", "role": "Software Engineer"}],
        },
    )
    assert upd_2.status_code == 200
    assert upd_2.json()["profile_completion_score"] == 85

    # Upload resume (+15) -> 100
    resume_res = client.post(
        "/api/employees/me/resume",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("resume.pdf", b"%PDF-1.4 fake pdf content", "application/pdf")},
    )
    assert resume_res.status_code == 200
    assert resume_res.json()["profile_completion_score"] == 100
    assert resume_res.json()["resume_url"].startswith("/uploads/resumes/")


def test_company_registration_enforces_9_field_quiz_and_documents(client):
    # Missing documents -> 422
    bad_payload = valid_administration_payload()
    bad_payload["documents"] = []
    res_no_docs = client.post("/api/auth/register/administration", json=bad_payload)
    assert res_no_docs.status_code == 422

    # Missing quiz field (registration_info) -> 422
    bad_quiz = valid_administration_payload("badquiz@acmecorp.com")
    del bad_quiz["quiz"]["registration_info"]
    res_bad_quiz = client.post("/api/auth/register/administration", json=bad_quiz)
    assert res_bad_quiz.status_code == 422


def test_company_license_validity_18_month_flagging_and_badge_protection(
    client, admin_user
):
    # Upload document first via /api/uploads/documents
    upload_res = client.post(
        "/api/uploads/documents",
        files={"file": ("license.pdf", b"%PDF-1.4 license", "application/pdf")},
    )
    assert upload_res.status_code == 201
    uploaded_url = upload_res.json()["file_url"]

    # 1. Company with >= 18 months license validity (730 days) -> NOT flagged
    valid_comp = valid_administration_payload(
        email="valid@established.com", expiry_days_from_today=730
    )
    valid_comp["documents"][0]["file_url"] = uploaded_url
    res_valid = client.post("/api/auth/register/administration", json=valid_comp)
    assert res_valid.status_code == 201
    assert res_valid.json()["flagged_for_admin_review"] is False
    assert res_valid.json()["company_profile"]["badge_type"] == "None"
    assert res_valid.json()["company_profile"]["verification_status"] == "Pending"

    # 2. Company with < 18 months license validity (180 days) -> FLAGGED for Admin review
    short_comp = valid_administration_payload(
        email="short@startup.com", expiry_days_from_today=180
    )
    short_comp["is_startup"] = True
    short_comp["quiz"]["company_name"] = "Short License Startup"
    res_short = client.post("/api/auth/register/administration", json=short_comp)
    assert res_short.status_code == 201
    short_data = res_short.json()
    assert short_data["flagged_for_admin_review"] is True
    doc = short_data["company_profile"]["documents"][0]
    assert doc["flagged_for_admin_review"] is True
    assert doc["ai_verification_notes"].startswith("FLAGGED:")

    # Company cannot self-assign a verification badge
    comp_token = short_data["access_token"]
    tamper_res = client.put(
        "/api/companies/me",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"badge_type": "Blue_Tick"},
    )
    assert tamper_res.status_code == 422

    # Admin sees flagged/pending companies in /api/internal-admin-portal/companies/flagged
    admin_token = client.post(
        "/api/internal-admin-portal/login",
        json={"email": admin_user.email, "password": "SuperAdminPass!2026"},
    ).json()["access_token"]

    flagged_list = client.get(
        "/api/internal-admin-portal/companies/flagged",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert flagged_list.status_code == 200
    assert len(flagged_list.json()) == 2

    # Admin approves and grants Yellow_Tick to startup
    startup_id = short_data["company_profile"]["company_id"]
    verify_res = client.patch(
        f"/api/internal-admin-portal/companies/{startup_id}/verification",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"verification_status": "Approved", "badge_type": "Yellow_Tick"},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["verification_status"] == "Approved"
    assert verify_res.json()["badge_type"] == "Yellow_Tick"
