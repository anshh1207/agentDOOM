"""Tests for Modules 3 to 7 (FR-11 to FR-33): Gemini AI, Jobs, Applications, and BR-05 Networking."""

from datetime import date, timedelta
from unittest.mock import patch

from backend.config import get_settings
from backend.models import AIMatch
from backend.tests.conftest import (
    valid_administration_payload,
    valid_employee_payload,
)


def _register_employee(client, email: str = "emp1@example.com"):
    res = client.post("/api/auth/register/employee", json=valid_employee_payload(email))
    assert res.status_code == 201
    return res.json()


def _register_company(client, email: str = "comp1@example.com", name: str = "Acme Cloud Corp"):
    payload = valid_administration_payload(email=email)
    payload["quiz"]["company_name"] = name
    res = client.post("/api/auth/register/administration", json=payload)
    assert res.status_code == 201
    return res.json()


def _login_admin(client, admin_user):
    res = client.post(
        "/api/internal-admin-portal/login",
        json={"email": admin_user.email, "password": "SuperAdminPass!2026"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


def test_gemini_company_doc_prescreen_and_admin_badge_assignment(client, admin_user):
    comp = _register_company(client, "verify@enterprise.com", "Enterprise Solutions Ltd")
    comp_token = comp["access_token"]
    company_id = comp["company_profile"]["company_id"]

    settings = get_settings()
    original_key = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = "test-fake-gemini-key"
    try:
        mock_ai_doc = {
            "extracted_company_name": "Enterprise Solutions Ltd",
            "registration_number": "CIN-U72900KA2022PTC123456",
            "expiry_date": (date.today() + timedelta(days=900)).isoformat(),
            "is_valid_18_months": True,
            "recommended_badge": "Blue_Tick",
            "admin_notes": "Established enterprise registration matches quiz details.",
        }

        with patch(
            "backend.services.gemini_ai.verify_company_document",
            return_value=mock_ai_doc,
        ) as mock_verify:
            upload_res = client.post(
                "/api/companies/me/documents",
                headers={"Authorization": f"Bearer {comp_token}"},
                data={"document_type": "Tax License"},
                files={
                    "file": (
                        "tax_license.pdf",
                        b"%PDF-1.4 sample tax certificate",
                        "application/pdf",
                    )
                },
            )
            assert upload_res.status_code == 201
            assert mock_verify.call_count == 1
            doc_body = upload_res.json()
            assert doc_body["flagged_for_admin_review"] is False
            assert "Recommended: Blue_Tick" in doc_body["ai_verification_notes"]

            # Admin triggers AI pre-screen endpoint & assigns Blue_Tick
            admin_token = _login_admin(client, admin_user)
            doc_id = doc_body["document_id"]
            prescreen_res = client.post(
                f"/api/internal-admin-portal/companies/{company_id}/documents/{doc_id}/ai-prescreen",
                headers={"Authorization": f"Bearer {admin_token}"},
            )
            assert prescreen_res.status_code == 200
            assert prescreen_res.json()["ai_analysis"]["recommended_badge"] == "Blue_Tick"

            verify_res = client.patch(
                f"/api/internal-admin-portal/companies/{company_id}/verification",
                headers={"Authorization": f"Bearer {admin_token}"},
                json={
                    "verification_status": "Approved",
                    "badge_type": "Blue_Tick",
                    "admin_notes": "Verified enterprise docs.",
                },
            )
            assert verify_res.status_code == 200
            assert verify_res.json()["badge_type"] == "Blue_Tick"
            assert verify_res.json()["verification_status"] == "Approved"
    finally:
        settings.GEMINI_API_KEY = original_key


def test_gemini_resume_pdf_autofill_and_completion_score(client):
    emp = _register_employee(client, "resume.ai@example.com")
    emp_token = emp["access_token"]
    assert emp["employee_profile"]["profile_completion_score"] == 20

    settings = get_settings()
    original_key = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = "test-fake-gemini-key"
    try:
        mock_resume = {
            "headline": "Full Stack FastAPI & React Engineer",
            "skills": ["Python", "FastAPI", "React", "PostgreSQL"],
            "education": ["B.Tech Computer Science - IIT (2022)"],
            "experience": ["Software Engineer at CloudTech (2022-2026)"],
            "certifications": ["AWS Solutions Architect"],
            "total_experience_years": 4.0,
        }

        with patch(
            "backend.services.gemini_ai.parse_resume_pdf",
            return_value=mock_resume,
        ) as mock_parse:
            res = client.post(
                "/api/uploads/resume",
                headers={"Authorization": f"Bearer {emp_token}"},
                files={
                    "file": (
                        "candidate_resume.pdf",
                        b"%PDF-1.4 resume bytes",
                        "application/pdf",
                    )
                },
            )
            assert res.status_code == 201
            assert mock_parse.call_count == 1
            profile = res.json()
            assert profile["headline"] == "Full Stack FastAPI & React Engineer"
            assert "FastAPI" in profile["skills"]
            assert len(profile["education"]) == 1
            assert len(profile["experience"]) == 1
            assert profile["extracted_resume_data"]["total_experience_years"] == 4.0
            # Quiz(20) + Headline(10) + Education(15) + Skills(15) + Experience(15) + Resume(15) = 90
            assert profile["profile_completion_score"] == 90
    finally:
        settings.GEMINI_API_KEY = original_key


def test_job_crud_filters_and_ai_job_recommendations(client, db_session):
    emp = _register_employee(client, "seeker@example.com")
    emp_token = emp["access_token"]

    comp1 = _register_company(client, "hiring1@acme.com", "Acme AI")
    comp1_token = comp1["access_token"]
    comp2 = _register_company(client, "hiring2@beta.com", "Beta Corp")
    comp2_token = comp2["access_token"]

    # Create two open jobs + one closed job
    j1 = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp1_token}"},
        json={
            "title": "Backend Python Developer",
            "description": "Build scalable FastAPI microservices and AI pipelines.",
            "required_skills": ["Python", "FastAPI", "SQL"],
            "qualifications": "B.Tech CS",
            "job_type": "Full-Time",
            "salary_min": 100000.0,
            "salary_max": 160000.0,
            "location": "Bengaluru",
            "vacancies": 2,
        },
    )
    assert j1.status_code == 201
    job1_id = j1.json()["job_id"]

    j2 = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp2_token}"},
        json={
            "title": "Part-Time Frontend Intern",
            "description": "Build responsive React interfaces with Tailwind CSS.",
            "required_skills": ["React", "TypeScript"],
            "job_type": "Internship",
            "salary_min": 30000.0,
            "salary_max": 50000.0,
            "location": "Mumbai",
            "vacancies": 1,
        },
    )
    assert j2.status_code == 201
    job2_id = j2.json()["job_id"]

    # Cross-company update is forbidden
    forbidden_upd = client.patch(
        f"/api/jobs/{job1_id}/status",
        headers={"Authorization": f"Bearer {comp2_token}"},
        json={"status": "Closed"},
    )
    assert forbidden_upd.status_code == 403

    # Filter by location, salary_min, and job_type
    filtered = client.get(
        "/api/jobs",
        params={"location": "Bengaluru", "salary_min": 120000, "job_type": "Full-Time"},
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["job_id"] == job1_id

    # Save & list saved jobs
    save_res = client.post(
        f"/api/jobs/{job1_id}/save",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert save_res.status_code == 201
    saved_list = client.get(
        "/api/jobs/saved",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert len(saved_list.json()) == 1

    # AI Recommendations using evaluate_job_match
    settings = get_settings()
    original_key = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = "test-fake-gemini-key"
    try:
        def _fake_eval(_emp_data, job_data):
            if "Backend" in job_data["title"]:
                return {
                    "match_score": 92.5,
                    "match_explanation": "Strong Python & FastAPI overlap.",
                    "missing_skills": ["Docker"],
                }
            return {
                "match_score": 45.0,
                "match_explanation": "Missing frontend stack.",
                "missing_skills": ["React", "TypeScript"],
            }

        with patch(
            "backend.services.gemini_ai.evaluate_job_match",
            side_effect=_fake_eval,
        ):
            rec_res = client.get(
                "/api/jobs/recommendations",
                headers={"Authorization": f"Bearer {emp_token}"},
                params={"location": "Bengaluru", "salary_min": 100000, "job_type": "Full-Time"},
            )
            assert rec_res.status_code == 200
            recs = rec_res.json()
            assert len(recs) == 1
            assert recs[0]["job"]["job_id"] == job1_id
            assert recs[0]["match_score"] == 92.5
            assert recs[0]["missing_skills"] == ["Docker"]

            # Verify AIMatch persisted in DB
            stored = db_session.query(AIMatch).filter(AIMatch.job_id == job1_id).first()
            assert stored is not None
            assert stored.match_score == 92.5
    finally:
        settings.GEMINI_API_KEY = original_key


def test_6_state_application_workflow_closed_job_and_withdrawal(client):
    emp1 = _register_employee(client, "app1@example.com")
    emp1_token = emp1["access_token"]
    emp2 = _register_employee(client, "app2@example.com")
    emp2_token = emp2["access_token"]

    comp = _register_company(client, "employer@example.com", "Hiring Co")
    comp_token = comp["access_token"]

    # Create Open job
    job_res = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={
            "title": "Platform Engineer",
            "description": "Manage cloud infrastructure and CI/CD pipelines.",
            "required_skills": ["Python", "Kubernetes"],
            "location": "Remote",
        },
    )
    job_id = job_res.json()["job_id"]

    # Employee 1 applies with resume_url
    apply_res = client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"job_id": job_id, "resume_url": "/uploads/resumes/emp1.pdf"},
    )
    assert apply_res.status_code == 201
    app1_id = apply_res.json()["application_id"]
    assert apply_res.json()["status"] == "Applied"

    # Invalid skip transition Applied -> Selected is rejected (400)
    bad_step = client.patch(
        f"/api/applications/{app1_id}/status",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"status": "Selected"},
    )
    assert bad_step.status_code == 400

    # Valid 6-state progression: Applied -> Under Review -> Shortlisted -> Interview Scheduled -> Selected
    for next_state, extra in [
        ("Under Review", None),
        ("Shortlisted", None),
        (
            "Interview Scheduled",
            {"date": "2026-12-20", "time": "11:00 IST", "mode": "Video"},
        ),
        ("Selected", None),
    ]:
        body = {"status": next_state}
        if extra:
            body["interview_details"] = extra
        step_res = client.patch(
            f"/api/applications/{app1_id}/status",
            headers={"Authorization": f"Bearer {comp_token}"},
            json=body,
        )
        assert step_res.status_code == 200
        assert step_res.json()["status"] == next_state

    # Finalized application cannot be withdrawn
    bad_withdraw = client.patch(
        f"/api/applications/{app1_id}/withdraw",
        headers={"Authorization": f"Bearer {emp1_token}"},
    )
    assert bad_withdraw.status_code == 400

    # Employee 2 applies, then withdraws while active
    apply2 = client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp2_token}"},
        json={"job_id": job_id, "resume_url": "/uploads/resumes/emp2.pdf"},
    )
    assert apply2.status_code == 201
    app2_id = apply2.json()["application_id"]

    withdraw_res = client.patch(
        f"/api/applications/{app2_id}/withdraw",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert withdraw_res.status_code == 200
    assert withdraw_res.json()["is_withdrawn"] is True

    # Company cannot transition a withdrawn application
    after_withdraw = client.patch(
        f"/api/applications/{app2_id}/status",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"status": "Under Review"},
    )
    assert after_withdraw.status_code == 400

    # Close job -> new applications immediately rejected (BR-06)
    close_res = client.patch(
        f"/api/jobs/{job_id}/status",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"status": "Closed"},
    )
    assert close_res.status_code == 200

    emp3 = _register_employee(client, "app3@example.com")
    closed_apply = client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp3['access_token']}"},
        json={"job_id": job_id, "resume_url": "/uploads/resumes/emp3.pdf"},
    )
    assert closed_apply.status_code == 400


def test_asymmetric_networking_strict_br05_enforcement(client, admin_user):
    emp1 = _register_employee(client, "net_emp1@example.com")
    emp2 = _register_employee(client, "net_emp2@example.com")
    comp1 = _register_company(client, "net_comp1@example.com", "Alpha Corp")
    comp2 = _register_company(client, "net_comp2@example.com", "Omega Corp")

    emp1_token, emp1_id = emp1["access_token"], emp1["user"]["user_id"]
    emp2_token, emp2_id = emp2["access_token"], emp2["user"]["user_id"]
    comp1_token, comp1_id = comp1["access_token"], comp1["user"]["user_id"]
    comp2_token, comp2_id = comp2["access_token"], comp2["user"]["user_id"]

    # BR-05 STRICT BLOCK: Administration CANNOT connect with or follow Employee -> HTTP 403
    comp_connect_emp = client.post(
        "/api/networking/connections",
        headers={"Authorization": f"Bearer {comp1_token}"},
        json={"receiver_id": emp1_id, "connection_type": "Connect"},
    )
    assert comp_connect_emp.status_code == 403

    comp_follow_emp = client.post(
        f"/api/networking/follow/{emp1_id}",
        headers={"Authorization": f"Bearer {comp1_token}"},
    )
    assert comp_follow_emp.status_code == 403

    # Employee -> Employee Connect + Accept works
    emp_connect_emp = client.post(
        "/api/networking/connections",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": emp2_id, "connection_type": "Connect"},
    )
    assert emp_connect_emp.status_code == 201
    assert emp_connect_emp.json()["status"] == "Pending"
    conn_id = emp_connect_emp.json()["connection_id"]

    accept_res = client.patch(
        f"/api/networking/connections/{conn_id}/respond",
        headers={"Authorization": f"Bearer {emp2_token}"},
        json={"status": "Accepted"},
    )
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "Accepted"

    # Employee -> Administration Follow & Connect both allowed
    emp_follow_comp = client.post(
        f"/api/networking/follow/{comp1_id}",
        headers={"Authorization": f"Bearer {emp1_token}"},
    )
    assert emp_follow_comp.status_code == 201
    assert emp_follow_comp.json()["status"] == "Accepted"

    # Administration -> Administration Connect & Follow allowed
    comp_follow_comp = client.post(
        f"/api/networking/follow/{comp2_id}",
        headers={"Authorization": f"Bearer {comp1_token}"},
    )
    assert comp_follow_comp.status_code == 201
    assert comp_follow_comp.json()["status"] == "Accepted"

    # Suggestions for Administration exclude Employees and hidden Admin
    comp_suggestions = client.get(
        "/api/networking/suggestions",
        headers={"Authorization": f"Bearer {comp1_token}"},
    )
    assert comp_suggestions.status_code == 200
    suggested_roles = {u["role"] for u in comp_suggestions.json()}
    assert "Employee" not in suggested_roles
    assert "Admin" not in suggested_roles

    # Targeting hidden Admin returns 404 (never reveals Admin existence)
    target_admin = client.post(
        "/api/networking/connections",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": admin_user.user_id, "connection_type": "Connect"},
    )
    assert target_admin.status_code == 404
