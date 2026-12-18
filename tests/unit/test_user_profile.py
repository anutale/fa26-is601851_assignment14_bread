import pytest

from app.models.user import User


def _user_with_password(password: str) -> User:
    return User(
        username="profileuser",
        email="profile@example.com",
        first_name="Profile",
        last_name="User",
        password=User.hash_password(password),
    )


def test_change_password_hashes_new_password():
    user = _user_with_password("CurrentPass123!")
    old_hash = user.password

    user.change_password("CurrentPass123!", "NewPassword456!")

    assert user.password != old_hash
    assert user.password != "NewPassword456!"
    assert user.verify_password("NewPassword456!")
    assert not user.verify_password("CurrentPass123!")
    assert user.updated_at is not None


def test_change_password_rejects_incorrect_current_password():
    user = _user_with_password("CurrentPass123!")
    old_hash = user.password

    with pytest.raises(ValueError, match="Current password is incorrect"):
        user.change_password("WrongPassword123!", "NewPassword456!")

    assert user.password == old_hash


def test_change_password_rejects_same_password():
    user = _user_with_password("CurrentPass123!")
    old_hash = user.password

    with pytest.raises(ValueError, match="different from current password"):
        user.change_password("CurrentPass123!", "CurrentPass123!")

    assert user.password == old_hash
