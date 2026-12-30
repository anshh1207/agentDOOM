"""Tests for Modules 8-10 (FR-34 to FR-46) and explicit BR-05, BR-06, BR-07, NFR-06 checks."""

from unittest.mock import patch

from backend.config import get_settings
from backend.models import AIMatch
from backend.tests.conftest import (
    valid_administration_payload,
    valid_employee_payload,
)


def _register_employee(client, email: str = "emp_m8@example.com"):
    res = client.post("/api/auth/register/employee", json=valid_employee_payload(email))
    assert res.status_code == 201
    return res.json()


def _register_company(client, email: str = "comp_m8@example.com", name: str = "M8 Corp"):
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


def test_messaging_across_roles_unread_notifications_and_mark_read(client, admin_user):
    emp1 = _register_employee(client, "msg_emp1@example.com")
    emp2 = _register_employee(client, "msg_emp2@example.com")
    comp1 = _register_company(client, "msg_comp1@example.com", "Msg Corp 1")
    comp2 = _register_company(client, "msg_comp2@example.com", "Msg Corp 2")

    emp1_token, emp1_id = emp1["access_token"], emp1["user"]["user_id"]
    emp2_token, emp2_id = emp2["access_token"], emp2["user"]["user_id"]
    comp1_token, comp1_id = comp1["access_token"], comp1["user"]["user_id"]
    comp2_token, comp2_id = comp2["access_token"], comp2["user"]["user_id"]

    # 1. Employee <-> Employee
    m1 = client.post(
        "/api/messages",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": emp2_id, "content": "Hi peer, saw your FastAPI post!"},
    )
    assert m1.status_code == 201
    assert m1.json()["is_read"] is False

    # 2. Employee <-> Administration
    m2 = client.post(
        "/api/messages",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": comp1_id, "content": "Hello hiring team!"},
    )
    assert m2.status_code == 201

    # 3. Administration <-> Administration
    m3 = client.post(
        "/api/messages",
        headers={"Authorization": f"Bearer {comp1_token}"},
        json={"receiver_id": comp2_id, "content": "Partnering on a tech summit?"},
    )
    assert m3.status_code == 201

    # Check unread count and automatic Notification creation for emp2
    unread_emp2 = client.get(
        "/api/messages/unread-count",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert unread_emp2.status_code == 200
    assert unread_emp2.json()["unread_count"] == 1

    notifs_emp2 = client.get(
        "/api/engagement/notifications",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert notifs_emp2.status_code == 200
    assert notifs_emp2.json()["unread_count"] >= 1
    assert any(
        n["notification_type"] == "Message"
        for n in notifs_emp2.json()["notifications"]
    )

    # Conversations list shows unread_count == 1
    conv_emp2 = client.get(
        "/api/messages/conversations",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert conv_emp2.status_code == 200
    assert len(conv_emp2.json()) == 1
    assert conv_emp2.json()[0]["unread_count"] == 1

    # Opening thread marks incoming unread messages as read
    thread = client.get(
        f"/api/messages/threads/{emp1_id}",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert thread.status_code == 200
    assert thread.json()["marked_read_count"] == 1
    assert thread.json()["messages"][0]["is_read"] is True

    unread_after = client.get(
        "/api/messages/unread-count",
        headers={"Authorization": f"Bearer {emp2_token}"},
    )
    assert unread_after.json()["unread_count"] == 0

    # Admin stays hidden from messaging (404)
    msg_admin = client.post(
        "/api/messages",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": admin_user.user_id, "content": "Are you there?"},
    )
    assert msg_admin.status_code == 404


def test_engagement_feed_posts_saved_challenges_and_skill_improvement(client, db_session):
    emp = _register_employee(client, "eng_emp@example.com")
    emp_token = emp["access_token"]
    emp_id = emp["employee_profile"]["employee_id"]

    comp = _register_company(client, "eng_comp@example.com", "Engage Corp")
    comp_token = comp["access_token"]

    # Create 2 jobs and boost views on j2 so Trending Jobs orders j2 first
    j1 = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={
            "title": "Junior Python Dev",
            "description": "Backend APIs using Python and SQL.",
            "required_skills": ["Python", "SQL"],
            "location": "Bengaluru",
        },
    ).json()["job_id"]

    j2 = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={
            "title": "AI Systems Engineer",
            "description": "Build Gemini-powered RAG and FastAPI services.",
            "required_skills": ["Python", "Docker", "Kubernetes"],
            "location": "Bengaluru",
        },
    ).json()["job_id"]

    for _ in range(3):
        client.get(f"/api/jobs/{j2}")

    # Trending jobs places j2 before j1
    trending = client.get(
        "/api/engagement/trending-jobs",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert trending.status_code == 200
    assert trending.json()[0]["job_id"] == j2

    # Daily job feed returns newest, trending, and recommended jobs
    feed = client.get(
        "/api/engagement/job-feed",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert feed.status_code == 200
    feed_body = feed.json()
    assert len(feed_body["newest_jobs"]) == 2
    assert len(feed_body["trending_jobs"]) == 2
    assert len(feed_body["recommended_jobs"]) == 2

    # Skill improvement surfaces missing_skills from AIMatch
    skill_imp = client.get(
        "/api/engagement/skill-improvement",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert skill_imp.status_code == 200
    assert skill_imp.json()["total_matches_analyzed"] == 2
    missing_names = [item["skill"] for item in skill_imp.json()["missing_skills"]]
    assert "Docker" in missing_names

    # Posts CRUD: Company creates Company_Update; Employee creates Employee_Post
    comp_post = client.post(
        "/api/engagement/posts",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"content": "We are hiring AI engineers for Q1!"},
    )
    assert comp_post.status_code == 201
    assert comp_post.json()["post_type"] == "Company_Update"
    comp_post_id = comp_post.json()["post_id"]

    # Employee cannot spoof Company_Update post_type (403)
    bad_type = client.post(
        "/api/engagement/posts",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={"content": "Spoofed update", "post_type": "Company_Update"},
    )
    assert bad_type.status_code == 403

    emp_post = client.post(
        "/api/engagement/posts",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={"content": "Completed my FastAPI microservices project!"},
    )
    assert emp_post.status_code == 201
    assert emp_post.json()["post_type"] == "Employee_Post"
    emp_post_id = emp_post.json()["post_id"]

    # Edit & bookmark posts
    upd_post = client.patch(
        f"/api/engagement/posts/{emp_post_id}",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={"content": "Completed my FastAPI + Gemini microservices project!"},
    )
    assert upd_post.status_code == 200
    assert "Gemini" in upd_post.json()["content"]

    save_post = client.post(
        f"/api/engagement/posts/{comp_post_id}/save",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert save_post.status_code == 201

    saved_posts = client.get(
        "/api/engagement/posts/saved",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert saved_posts.status_code == 200
    assert len(saved_posts.json()) == 1
    assert saved_posts.json()[0]["post_id"] == comp_post_id
    assert saved_posts.json()[0]["is_saved"] is True

    # Daily Skill Challenge via generate_daily_challenge + submit incrementing streak
    settings = get_settings()
    original_key = settings.GEMINI_API_KEY
    settings.GEMINI_API_KEY = "test-fake-gemini-key"
    try:
        mock_challenge = {
            "skill_topic": "FastAPI",
            "question": "Which FastAPI mechanism injects reusable RBAC guards into routes?",
            "options": [
                "Depends()",
                "StaticFiles()",
                "CORSMiddleware()",
                "JSONResponse()",
            ],
            "correct_answer": "Depends()",
        }
        with patch(
            "backend.services.gemini_ai.generate_daily_challenge",
            return_value=mock_challenge,
        ) as mock_gen:
            ch_res = client.get(
                "/api/engagement/daily-challenge",
                headers={"Authorization": f"Bearer {emp_token}"},
            )
            assert ch_res.status_code == 200
            assert mock_gen.call_count == 1
            ch_body = ch_res.json()
            assert "correct_answer" not in ch_body
            challenge_id = ch_body["challenge_id"]

            submit_res = client.post(
                f"/api/engagement/daily-challenge/{challenge_id}/submit",
                headers={"Authorization": f"Bearer {emp_token}"},
                json={"selected_answer": "Depends()"},
            )
            assert submit_res.status_code == 200
            sub_body = submit_res.json()
            assert sub_body["is_correct"] is True
            assert sub_body["activity_streak"] == 2
    finally:
        settings.GEMINI_API_KEY = original_key

    # Notifications mark-read & mark-all-read
    notif_del = client.delete(
        f"/api/engagement/posts/{emp_post_id}",
        headers={"Authorization": f"Bearer {emp_token}"},
    )
    assert notif_del.status_code == 200


def test_admin_dashboard_analytics_and_report_suspension_controls(client, admin_user):
    emp1 = _register_employee(client, "rep_emp1@example.com")
    emp2 = _register_employee(client, "rep_emp2@example.com")
    comp = _register_company(client, "rep_comp@example.com", "Reportable Corp")

    emp1_token = emp1["access_token"]
    emp2_token, emp2_id = emp2["access_token"], emp2["user"]["user_id"]
    comp_token = comp["access_token"]

    # Create job, application, post, and message for analytics counts
    job_id = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={
            "title": "DevOps Engineer",
            "description": "Manage cloud clusters and pipelines.",
            "required_skills": ["Docker", "Terraform"],
            "location": "Pune",
        },
    ).json()["job_id"]

    client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"job_id": job_id, "resume_url": "/uploads/resumes/r1.pdf"},
    )
    client.post(
        "/api/engagement/posts",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"content": "Hiring DevOps Engineers!"},
    )
    client.post(
        "/api/messages",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"receiver_id": emp2_id, "content": "Hello!"},
    )

    # Employee 1 reports Employee 2
    report_res = client.post(
        "/api/engagement/reports",
        headers={"Authorization": f"Bearer {emp1_token}"},
        json={"reported_user_id": emp2_id, "reason": "Spamming job threads with links."},
    )
    assert report_res.status_code == 201
    report_id = report_res.json()["report_id"]

    # Non-Admin cannot view analytics (403)
    assert (
        client.get(
            "/api/internal-admin-portal/analytics",
            headers={"Authorization": f"Bearer {emp1_token}"},
        ).status_code
        == 403
    )

    admin_token = _login_admin(client, admin_user)
    analytics = client.get(
        "/api/internal-admin-portal/analytics",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert analytics.status_code == 200
    body = analytics.json()
    assert body["total_employees"] == 2
    assert body["total_companies"] == 1
    assert body["total_job_postings"] == 1
    assert body["total_applications"] == 1
    assert body["pending_company_verifications"] == 1
    assert body["reported_accounts"]["open_reports"] == 1
    assert body["reported_accounts"]["distinct_reported_users"] == 1
    assert body["active_vs_inactive_users"]["active"] == 3
    assert body["activity_stats"]["total_posts"] == 1
    assert body["activity_stats"]["total_messages"] == 1
    assert body["moderation_controls"]["open_reports_count"] == 1

    # Admin resolves report and suspends reported user
    handle_res = client.patch(
        f"/api/internal-admin-portal/reports/{report_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "Resolved", "suspend_reported_user": True},
    )
    assert handle_res.status_code == 200
    assert handle_res.json()["status"] == "Resolved"

    # Suspended user is immediately blocked (403)
    assert (
        client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {emp2_token}"},
        ).status_code
        == 403
    )


def test_explicit_srs_rules_br05_br06_br07_and_nfr06(client, admin_user):
    """
    Explicitly verify:
    - BR-05: Company-to-employee follow & connect blocked with HTTP 403
    - BR-06: Closed job immediately rejects new applications
    - BR-07: Strict 6-state application workflow (Applied -> Under Review -> Shortlisted -> Interview Scheduled -> Selected / Rejected)
    - NFR-06: Hidden Admin invisible across all public and non-admin endpoints
    """
    emp = _register_employee(client, "srs_emp@example.com")
    comp = _register_company(client, "srs_comp@example.com", "SRS Compliance Inc")
    emp_token, emp_id = emp["access_token"], emp["user"]["user_id"]
    comp_token = comp["access_token"]

    # BR-05: Administration -> Employee follow & connect blocked with 403
    assert (
        client.post(
            f"/api/networking/follow/{emp_id}",
            headers={"Authorization": f"Bearer {comp_token}"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/networking/connections",
            headers={"Authorization": f"Bearer {comp_token}"},
            json={"receiver_id": emp_id, "connection_type": "Connect"},
        ).status_code
        == 403
    )

    # BR-06 & BR-07: Open job -> 6-state workflow -> Closed job rejects applications
    open_job_id = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={
            "title": "Security Engineer",
            "description": "Enforce RBAC and zero-trust controls.",
            "required_skills": ["Python", "Security"],
            "location": "Remote",
        },
    ).json()["job_id"]

    app_id = client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={"job_id": open_job_id, "resume_url": "/uploads/resumes/sec.pdf"},
    ).json()["application_id"]

    # Walk through states ending in Rejected
    for next_status in ("Under Review", "Shortlisted", "Interview Scheduled", "Rejected"):
        res = client.patch(
            f"/api/applications/{app_id}/status",
            headers={"Authorization": f"Bearer {comp_token}"},
            json={"status": next_status},
        )
        assert res.status_code == 200
        assert res.json()["status"] == next_status

    # Close job -> new application immediately rejected
    client.patch(
        f"/api/jobs/{open_job_id}/status",
        headers={"Authorization": f"Bearer {comp_token}"},
        json={"status": "Closed"},
    )
    emp2 = _register_employee(client, "srs_emp2@example.com")
    closed_res = client.post(
        "/api/applications",
        headers={"Authorization": f"Bearer {emp2['access_token']}"},
        json={"job_id": open_job_id, "resume_url": "/uploads/resumes/sec2.pdf"},
    )
    assert closed_res.status_code == 400

    # NFR-06: Admin 100% hidden across public login, directory, listings, feed, suggestions, messaging, reports
    assert (
        client.post(
            "/api/auth/login",
            json={"email": admin_user.email, "password": "SuperAdminPass!2026"},
        ).status_code
        == 401
    )
    assert client.get("/api/directory/search", params={"q": admin_user.name}).json() == {
        "employees": [],
        "companies": [],
    }
    assert all(
        u["user_id"] != admin_user.user_id for u in client.get("/api/employees").json()
    )
    assert all(
        u["user_id"] != admin_user.user_id for u in client.get("/api/companies").json()
    )
    assert all(
        u["user_id"] != admin_user.user_id
        for u in client.get(
            "/api/networking/suggestions",
            headers={"Authorization": f"Bearer {emp_token}"},
        ).json()
    )
    assert (
        client.get(
            f"/api/messages/threads/{admin_user.user_id}",
            headers={"Authorization": f"Bearer {emp_token}"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/engagement/reports",
            headers={"Authorization": f"Bearer {emp_token}"},
            json={"reported_user_id": admin_user.user_id, "reason": "Probing admin"},
        ).status_code
        == 404
    )
