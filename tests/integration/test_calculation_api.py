from uuid import uuid4

import requests


def test_modulus_calculation_route_create_and_update(fastapi_server):
    base_url = fastapi_server.rstrip("/")
    suffix = uuid4().hex
    credentials = {
        "first_name": "Modulus",
        "last_name": "Tester",
        "email": f"modulus-{suffix}@example.com",
        "username": f"modulus-{suffix}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    register_response = requests.post(
        f"{base_url}/auth/register",
        json=credentials,
    )
    assert register_response.status_code == 201, register_response.text

    login_response = requests.post(
        f"{base_url}/auth/login",
        json={
            "username": credentials["username"],
            "password": credentials["password"],
        },
    )
    assert login_response.status_code == 200, login_response.text
    headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    calculations_url = f"{base_url}/calculations"
    create_response = requests.post(
        calculations_url,
        json={"type": "modulus", "inputs": [29, 6, 4]},
        headers=headers,
    )
    assert create_response.status_code == 201, create_response.text
    calculation = create_response.json()
    assert calculation["type"] == "modulus"
    assert calculation["result"] == 1

    update_response = requests.put(
        f"{calculations_url}/{calculation['id']}",
        json={"inputs": [45, 7]},
        headers=headers,
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["result"] == 3

    invalid_create = requests.post(
        calculations_url,
        json={"type": "modulus", "inputs": [10, 0]},
        headers=headers,
    )
    assert invalid_create.status_code == 422

    invalid_update = requests.put(
        f"{calculations_url}/{calculation['id']}",
        json={"inputs": [45, 0]},
        headers=headers,
    )
    assert invalid_update.status_code == 400
    persisted_calculation = requests.get(
        f"{calculations_url}/{calculation['id']}",
        headers=headers,
    )
    assert persisted_calculation.status_code == 200
    assert persisted_calculation.json()["inputs"] == [45, 7]


def test_calculation_history_stats_are_authenticated_and_user_scoped(
    fastapi_server,
):
    base_url = fastapi_server.rstrip("/")
    unauthorized_response = requests.get(f"{base_url}/calculations/stats")
    assert unauthorized_response.status_code == 401

    def register_and_login(username_prefix):
        suffix = uuid4().hex
        credentials = {
            "first_name": "History",
            "last_name": "Tester",
            "email": f"{username_prefix}-{suffix}@example.com",
            "username": f"{username_prefix}-{suffix}",
            "password": "SecurePass123!",
            "confirm_password": "SecurePass123!",
        }
        register_response = requests.post(
            f"{base_url}/auth/register",
            json=credentials,
        )
        assert register_response.status_code == 201, register_response.text
        login_response = requests.post(
            f"{base_url}/auth/login",
            json={
                "username": credentials["username"],
                "password": credentials["password"],
            },
        )
        assert login_response.status_code == 200, login_response.text
        return {
            "Authorization": f"Bearer {login_response.json()['access_token']}"
        }

    owner_headers = register_and_login("history-owner")
    other_user_headers = register_and_login("history-other")
    calculations_url = f"{base_url}/calculations"

    first_calculation = requests.post(
        calculations_url,
        json={"type": "addition", "inputs": [1, 2]},
        headers=owner_headers,
    )
    second_calculation = requests.post(
        calculations_url,
        json={"type": "addition", "inputs": [1, 2, 3, 4]},
        headers=owner_headers,
    )
    assert first_calculation.status_code == 201, first_calculation.text
    assert second_calculation.status_code == 201, second_calculation.text

    stats_url = f"{calculations_url}/stats"
    owner_stats = requests.get(stats_url, headers=owner_headers)
    assert owner_stats.status_code == 200, owner_stats.text
    assert owner_stats.json() == {
        "total_calculations": 2,
        "average_operands": 3.0,
    }

    other_user_stats = requests.get(stats_url, headers=other_user_headers)
    assert other_user_stats.status_code == 200, other_user_stats.text
    assert other_user_stats.json() == {
        "total_calculations": 0,
        "average_operands": 0.0,
    }

    updated_calculation = requests.put(
        f"{calculations_url}/{first_calculation.json()['id']}",
        json={"inputs": [1, 2, 3]},
        headers=owner_headers,
    )
    assert updated_calculation.status_code == 200, updated_calculation.text
    updated_stats = requests.get(stats_url, headers=owner_headers)
    assert updated_stats.json()["average_operands"] == 3.5

    delete_response = requests.delete(
        f"{calculations_url}/{second_calculation.json()['id']}",
        headers=owner_headers,
    )
    assert delete_response.status_code == 204
    deleted_stats = requests.get(stats_url, headers=owner_headers)
    assert deleted_stats.json() == {
        "total_calculations": 1,
        "average_operands": 3.0,
    }
