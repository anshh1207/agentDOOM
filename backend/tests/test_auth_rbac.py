"""Tests for Module 1 (FR-01 to FR-06): Auth, JWT, Password Hashing, and RBAC."""

from datetime import date, timedelta

from backend.models import AccountStatus, User, UserRole
from backend.security import verify_password
from backend.services.profile_service import update_daily_activity_streak
from backend.tests.conftest import (
    valid_administration_payload,
    valid_employee_payload,
)


def test_health_check(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_password_hashing_and_separate_logins(client, db_session):
    emp_res = client.post("/api/auth/register/employee", json=valid_employee_payload())
    assert emp_res.status_code == 201
    emp_data = emp_res.json()
    assert emp_data["user"]["role"] == "Employee"
    assert emp_data["access_token"]

    comp_res = client.post(
        "/api/auth/register/administration",
        json=valid_administration_payload(),
    )
    assert comp_res.status_code == 201
    comp_data = comp_res.json()
    assert comp_data["user"]["role"] == "Administration"
    assert comp_data["access_token"]

    # Password is stored hashed with Argon2id, never plaintext
    emp_user = db_session.query(User).filter(User.email == "jane.doe@example.com").one()
    assert emp_user.password_hash.startswith("$argon2")
    assert emp_user.password_hash != "StrongPassword!123"
    assert verify_password("StrongPassword!123", emp_user.password_hash)

    # Employee login works at /login/employee, blocked at /login/administration
    ok_emp = client.post(
        "/api/auth/login/employee",
        json={"email": "jane.doe@example.com", "password": "StrongPassword!123"},
    )
    assert ok_emp.status_code == 200

    wrong_portal_emp = client.post(
        "/api/auth/login/administration",
        json={"email": "jane.doe@example.com", "password": "StrongPassword!123"},
    )
    assert wrong_portal_emp.status_code == 403

    # Administration login works at /login/administration, blocked at /login/employee
    ok_comp = client.post(
        "/api/auth/login/administration",
        json={"email": "hr@acmecorp.com", "password": "CompanyStrongPass!123"},
    )
    assert ok_comp.status_code == 200

    wrong_portal_comp = client.post(
        "/api/auth/login/employee",
        json={"email": "hr@acmecorp.com", "password": "CompanyStrongPass!123"},
    )
    assert wrong_portal_comp.status_code == 403


def test_hidden_admin_isolation_and_rbac(client, admin_user):
    # Register an Employee and a Company so directory is non-empty
    emp_res = client.post("/api/auth/register/employee", json=valid_employee_payload())
    emp_token = emp_res.json()["access_token"]

    comp_res = client.post(
        "/api/auth/register/administration",
        json=valid_administration_payload(),
    )
    comp_token = comp_res.json()["access_token"]

    # Admin CANNOT authenticate on public login endpoints (existence is hidden -> 401)
    for public_login in (
        "/api/auth/login",
        "/api/auth/login/employee",
        "/api/auth/login/administration",
    ):
        res = client.post(
            public_login,
            json={
                "email": admin_user.email,
                "password": "SuperAdminPass!2026",
            },
        )
        assert res.status_code == 401

    # Admin CAN authenticate on /api/internal-admin-portal/login
    admin_login = client.post(
        "/api/internal-admin-portal/login",
        json={
            "email": admin_user.email,
            "password": "SuperAdminPass!2026",
        },
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]
    assert admin_login.json()["user"]["role"] == "Admin"

    # Non-Admin roles are strictly blocked from /api/internal-admin-portal/*
    for token in (emp_token, comp_token):
        res = client.get(
            "/api/internal-admin-portal/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 403

    # Admin must NEVER appear in public directory search or listings
    dir_res = client.get("/api/directory/search")
    assert dir_res.status_code == 200
    dir_body = dir_res.json()
    emp_names = [e["name"] for e in dir_body["employees"]]
    comp_names = [c["name"] for c in dir_body["companies"]]
    assert "Secret System Admin" not in emp_names
    assert "Secret System Admin" not in comp_names

    secret_search = client.get("/api/directory/search", params={"q": "Secret System Admin"})
    assert secret_search.status_code == 200
    assert secret_search.json() == {"employees": [], "companies": []}

    # Admin can inspect users inside internal portal
    portal_users = client.get(
        "/api/internal-admin-portal/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert portal_users.status_code == 200
    assert len(portal_users.json()) == 3


def test_rbac_cross_role_profile_guards_and_account_status(client, admin_user):
    emp_token = client.post(
        "/api/auth/register/employee", json=valid_employee_payload()
    ).json()["access_token"]
    comp_token = client.post(
        "/api/auth/register/administration", json=valid_administration_payload()
    ).json()["access_token"]

    # Employee cannot access Company /me, Company cannot access Employee /me
    assert (
        client.get(
            "/api/companies/me",
            headers={"Authorization": f"Bearer {emp_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/employees/me",
            headers={"Authorization": f"Bearer {comp_token}"},
        ).status_code
        == 403
    )

    # Change password works and invalidates old password
    pw_res = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={
            "current_password": "StrongPassword!123",
            "new_password": "NewStrongPassword!456",
        },
    )
    assert pw_res.status_code == 200
    assert (
        client.post(
            "/api/auth/login/employee",
            json={"email": "jane.doe@example.com", "password": "StrongPassword!123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login/employee",
            json={"email": "jane.doe@example.com", "password": "NewStrongPassword!456"},
        ).status_code
        == 200
    )

    # Admin suspends Employee -> Employee token and login are blocked with 403
    admin_token = client.post(
        "/api/internal-admin-portal/login",
        json={"email": admin_user.email, "password": "SuperAdminPass!2026"},
    ).json()["access_token"]

    emp_me = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {emp_token}"}
    ).json()
    emp_user_id = emp_me["user"]["user_id"]

    suspend_res = client.patch(
        f"/api/internal-admin-portal/users/{emp_user_id}/status",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"account_status": AccountStatus.SUSPENDED.value},
    )
    assert suspend_res.status_code == 200
    assert suspend_res.json()["account_status"] == "Suspended"

    blocked_me = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {emp_token}"}
    )
    assert blocked_me.status_code == 403


def test_activity_streak_logic():
    user = User(
        name="Streak Tester",
        email="streak@example.com",
        password_hash="x",
        role=UserRole.EMPLOYEE,
        activity_streak=1,
        last_active_date=date(2026, 12, 10),
    )
    # Same day: no increment
    assert update_daily_activity_streak(user, today=date(2026, 12, 10)) is False
    assert user.activity_streak == 1

    # Consecutive day: increments
    assert update_daily_activity_streak(user, today=date(2026, 12, 11)) is True
    assert user.activity_streak == 2

    # Skipped a day: resets to 1
    assert update_daily_activity_streak(user, today=date(2026, 12, 13)) is True
    assert user.activity_streak == 1
