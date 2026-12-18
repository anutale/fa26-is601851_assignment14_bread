import json
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture
def base_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")


def _post_json(page: Page, url: str, payload: dict, headers: dict | None = None):
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    return page.context.request.post(
        url,
        data=json.dumps(payload),
        headers=request_headers,
    )


def _register_and_login(page: Page, base_url: str) -> dict:
    suffix = uuid4().hex
    user_data = {
        "first_name": "Playwright",
        "last_name": "Tester",
        "email": f"playwright-{suffix}@example.com",
        "username": f"playwright-{suffix}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    register_response = _post_json(
        page, f"{base_url}/auth/register", user_data
    )
    assert register_response.status == 201, register_response.text()

    login_response = _post_json(
        page,
        f"{base_url}/auth/login",
        {
            "username": user_data["username"],
            "password": user_data["password"],
        },
    )
    assert login_response.status == 200, login_response.text()
    return login_response.json()


def _open_authenticated_dashboard(page: Page, base_url: str) -> None:
    token_data = _register_and_login(page, base_url)
    page.add_init_script(
        "localStorage.setItem('access_token', "
        f"{json.dumps(token_data['access_token'])});"
        "localStorage.setItem('username', "
        f"{json.dumps(token_data['username'])});"
    )
    page.goto(f"{base_url}/dashboard")


def test_calculation_bread_workflow(page: Page, base_url: str) -> None:
    _open_authenticated_dashboard(page, base_url)

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("10, 5")
    page.get_by_role("button", name="Calculate").click()

    row = page.locator("#calculationsTable tr").filter(has_text="10, 5")
    expect(row).to_be_visible()
    expect(row).to_contain_text("15")

    row.get_by_role("link", name="View").click()
    calculation_id = page.url.rsplit("/", 1)[-1]
    expect(page.locator("#calcDetails")).to_contain_text("10, 5")
    expect(page.locator("#calcDetails")).to_contain_text("15")

    page.get_by_role("link", name="Edit Calculation").click()
    page.locator("#calcInputs").fill("6, 7")
    page.get_by_role("button", name="Save Changes").click()

    expect(page).to_have_url(
        f"{base_url}/dashboard/view/{calculation_id}", timeout=5000
    )
    expect(page.locator("#calcDetails")).to_contain_text("6, 7")
    expect(page.locator("#calcDetails")).to_contain_text("13")

    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#deleteBtn").click()
    expect(page).to_have_url(f"{base_url}/dashboard", timeout=5000)
    expect(page.get_by_text("No calculations found")).to_be_visible()


def test_dashboard_rejects_malformed_numeric_input(
    page: Page, base_url: str
) -> None:
    _open_authenticated_dashboard(page, base_url)
    calculation_posts = []
    page.on(
        "request",
        lambda request: calculation_posts.append(request)
        if request.method == "POST"
        and request.url.rstrip("/").endswith("/calculations")
        else None,
    )

    page.locator("#calcInputs").fill("1, 2abc, 3")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("valid numbers")

    page.locator("#calcType").select_option("division")
    page.locator("#calcInputs").fill("10, 0")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorMessage")).to_contain_text("Division by zero")

    page.locator("#calcType").select_option("modulus")
    page.locator("#calcInputs").fill("10, 0")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorMessage")).to_contain_text("Modulus by zero")
    assert calculation_posts == []


def test_dashboard_rejects_unsupported_operation(
    page: Page, base_url: str
) -> None:
    _open_authenticated_dashboard(page, base_url)
    calculation_posts = []
    page.on(
        "request",
        lambda request: calculation_posts.append(request)
        if request.method == "POST"
        and request.url.rstrip("/").endswith("/calculations")
        else None,
    )

    page.locator("#calcType").evaluate(
        """select => {
          select.add(new Option('Unsupported', 'unsupported'));
          select.value = 'unsupported';
        }"""
    )
    page.locator("#calcInputs").fill("1, 2")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("valid operation")
    assert calculation_posts == []


def test_calculation_api_rejects_unauthorized_and_invalid_requests(
    page: Page, base_url: str
) -> None:
    calculations_url = f"{base_url}/calculations"
    unauthorized_response = page.context.request.get(calculations_url)
    assert unauthorized_response.status == 401

    token_data = _register_and_login(page, base_url)
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    invalid_inputs_response = _post_json(
        page,
        calculations_url,
        {"type": "addition", "inputs": [1, "not-a-number"]},
        headers,
    )
    assert invalid_inputs_response.status == 422

    invalid_operation_response = _post_json(
        page,
        calculations_url,
        {"type": "unsupported", "inputs": [1, 2]},
        headers,
    )
    assert invalid_operation_response.status == 422

    missing_response = page.context.request.get(
        f"{calculations_url}/{uuid4()}",
        headers=headers,
    )
    assert missing_response.status == 404


def test_calculation_is_not_readable_by_another_user(
    page: Page, base_url: str
) -> None:
    calculations_url = f"{base_url}/calculations"
    owner_token = _register_and_login(page, base_url)["access_token"]
    create_response = _post_json(
        page,
        calculations_url,
        {"type": "addition", "inputs": [1, 2]},
        {"Authorization": f"Bearer {owner_token}"},
    )
    assert create_response.status == 201, create_response.text()
    calculation_id = create_response.json()["id"]

    other_user_token = _register_and_login(page, base_url)["access_token"]
    response = page.context.request.get(
        f"{calculations_url}/{calculation_id}",
        headers={"Authorization": f"Bearer {other_user_token}"},
    )
    assert response.status == 404


def test_dashboard_creates_and_displays_modulus_calculation(
    page: Page, base_url: str
) -> None:
    _open_authenticated_dashboard(page, base_url)

    page.locator("#calcType").select_option("modulus")
    page.locator("#calcInputs").fill("29, 6, 4")
    page.get_by_role("button", name="Calculate").click()

    row = page.locator("#calculationsTable tr").filter(has_text="29, 6, 4")
    expect(row).to_be_visible()
    expect(row).to_contain_text("1")

    row.get_by_role("link", name="View").click()
    expect(page.locator("#calcDetails")).to_contain_text("29, 6, 4")
    expect(page.locator("#calculationVisual")).to_contain_text("%")

    page.get_by_role("link", name="Edit Calculation").click()
    page.locator("#calcInputs").fill("-5, 3")
    expect(page.locator("#previewResult")).to_contain_text("1")
    page.get_by_role("button", name="Save Changes").click()
    expect(page.locator("#calcDetails")).to_contain_text("-5, 3")
    expect(page.locator("#calcDetails")).to_contain_text("1")


def test_dashboard_usage_summary_tracks_calculation_history(
    page: Page, base_url: str
) -> None:
    _open_authenticated_dashboard(page, base_url)

    expect(page.locator("#totalCalculations")).to_have_text("0")
    expect(page.locator("#averageOperands")).to_have_text("0.00")

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("10, 5")
    page.get_by_role("button", name="Calculate").click()
    expect(page.locator("#totalCalculations")).to_have_text("1")
    expect(page.locator("#averageOperands")).to_have_text("2.00")

    page.locator("#calcInputs").fill("1, 2, 3")
    page.get_by_role("button", name="Calculate").click()
    expect(page.locator("#totalCalculations")).to_have_text("2")
    expect(page.locator("#averageOperands")).to_have_text("2.50")

    second_row = page.locator("#calculationsTable tr").filter(
        has_text="1, 2, 3"
    )
    page.once("dialog", lambda dialog: dialog.accept())
    second_row.get_by_role("button", name="Delete").click()

    expect(page.locator("#totalCalculations")).to_have_text("1")
    expect(page.locator("#averageOperands")).to_have_text("2.00")


def test_user_can_update_profile_and_change_password(page: Page, base_url: str) -> None:
    suffix = uuid4().hex
    old_password = "CurrentPass123!"
    new_password = "NewPassword456!"
    username = f"profile-{suffix}"
    email = f"profile-{suffix}@example.com"
    register_response = _post_json(
        page,
        f"{base_url}/auth/register",
        {
            "first_name": "Profile",
            "last_name": "Tester",
            "email": email,
            "username": username,
            "password": old_password,
            "confirm_password": old_password,
        },
    )
    assert register_response.status == 201, register_response.text()

    page.goto(f"{base_url}/login")
    page.locator("#username").fill(username)
    page.locator("#password").fill(old_password)
    page.get_by_role("button", name="Sign in").click()
    expect(page).to_have_url(f"{base_url}/dashboard", timeout=7000)

    page.get_by_role("link", name="Profile").click()
    expect(page).to_have_url(f"{base_url}/profile")
    expect(page.locator("#profileUsername")).to_have_value(username)
    expect(page.locator("#profileEmail")).to_have_value(email)

    updated_username = f"renamed-{suffix}"
    updated_email = f"renamed-{suffix}@example.com"
    page.locator("#profileUsername").fill(updated_username)
    page.locator("#profileEmail").fill(updated_email)
    page.get_by_role("button", name="Save profile").click()
    expect(page.locator("#profileSuccess")).to_contain_text(
        "Profile updated successfully."
    )

    page.locator("#currentPassword").fill(old_password)
    page.locator("#newPassword").fill(new_password)
    page.locator("#confirmNewPassword").fill(new_password)
    page.get_by_role("button", name="Change password").click()
    expect(page).to_have_url(
        f"{base_url}/login?password_changed=1",
        timeout=5000,
    )
    expect(page.locator("#successMessage")).to_contain_text(
        "Please sign in with your new password."
    )

    page.locator("#username").fill(updated_username)
    page.locator("#password").fill(new_password)
    page.get_by_role("button", name="Sign in").click()
    expect(page).to_have_url(f"{base_url}/dashboard", timeout=7000)
    expect(page.locator("#layoutUserWelcome")).to_contain_text(updated_username)
