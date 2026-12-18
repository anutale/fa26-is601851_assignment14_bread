from uuid import uuid4

import requests
import pytest

from app.models.user import User


def _register_and_login(base_url: str, suffix: str) -> tuple[dict, str]:
    user_data = {
        "first_name": "Profile",
        "last_name": "Tester",
        "email": f"profile-{suffix}@example.com",
        "username": f"profile-{suffix}",
        "password": "CurrentPass123!",
        "confirm_password": "CurrentPass123!",
    }
    response = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response.status_code == 201, response.text

    response = requests.post(
        f"{base_url}/auth/login",
        json={"username": user_data["username"], "password": user_data["password"]},
    )
    assert response.status_code == 200, response.text
    return user_data, response.json()["access_token"]


def test_profile_and_password_changes_persist_in_database(
    fastapi_server, db_session
):
    base_url = fastapi_server.rstrip("/")
    suffix = uuid4().hex
    user_data, token = _register_and_login(base_url, suffix)
    headers = {"Authorization": f"Bearer {token}"}

    profile_response = requests.get(f"{base_url}/users/me", headers=headers)
    assert profile_response.status_code == 200
    assert profile_response.json()["username"] == user_data["username"]

    updated_profile = {
        "username": f"renamed-{suffix}",
        "email": f"renamed-{suffix}@example.com",
    }
    update_response = requests.patch(
        f"{base_url}/users/me",
        json=updated_profile,
        headers=headers,
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["username"] == updated_profile["username"]
    assert update_response.json()["email"] == updated_profile["email"]

    wrong_password_response = requests.post(
        f"{base_url}/users/me/password",
        json={
            "current_password": "WrongPassword123!",
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
        headers=headers,
    )
    assert wrong_password_response.status_code == 400

    password_response = requests.post(
        f"{base_url}/users/me/password",
        json={
            "current_password": user_data["password"],
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
        headers=headers,
    )
    assert password_response.status_code == 204

    user = db_session.query(User).filter(
        User.username == updated_profile["username"]
    ).one()
    assert user.email == updated_profile["email"]
    assert user.password != "NewPassword456!"
    assert user.verify_password("NewPassword456!")
    assert not user.verify_password(user_data["password"])

    old_login = requests.post(
        f"{base_url}/auth/login",
        json={
            "username": updated_profile["username"],
            "password": user_data["password"],
        },
    )
    assert old_login.status_code == 401

    new_login = requests.post(
        f"{base_url}/auth/login",
        json={
            "username": updated_profile["username"],
            "password": "NewPassword456!",
        },
    )
    assert new_login.status_code == 200, new_login.text


def test_profile_endpoints_require_authentication(fastapi_server):
    base_url = fastapi_server.rstrip("/")

    profile_response = requests.get(f"{base_url}/users/me")
    password_response = requests.post(
        f"{base_url}/users/me/password",
        json={
            "current_password": "CurrentPass123!",
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
    )

    assert profile_response.status_code == 401
    assert password_response.status_code == 401


@pytest.mark.parametrize("field", ["username", "email"])
def test_profile_update_rejects_duplicate_identity_fields(fastapi_server, field):
    base_url = fastapi_server.rstrip("/")
    suffix = uuid4().hex
    _, owner_token = _register_and_login(base_url, f"owner-{suffix}")
    other_user, _ = _register_and_login(base_url, f"other-{suffix}")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    response = requests.patch(
        f"{base_url}/users/me",
        json={field: other_user[field]},
        headers=owner_headers,
    )
    assert response.status_code == 409

    profile_response = requests.get(f"{base_url}/users/me", headers=owner_headers)
    assert profile_response.status_code == 200
    assert profile_response.json()[field] != other_user[field]
