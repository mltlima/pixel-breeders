import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction


pytestmark = pytest.mark.django_db


def test_user_model_uses_email_as_login_identifier(settings):
    User = get_user_model()

    assert settings.AUTH_USER_MODEL == "accounts.User"
    assert User.USERNAME_FIELD == "email"
    assert User.REQUIRED_FIELDS == []
    assert "username" not in [field.name for field in User._meta.fields]


def test_user_can_be_created_with_email_and_password():
    User = get_user_model()

    user = User.objects.create_user(email="Person@Example.COM", password="secret123")

    assert user.email == "person@example.com"
    assert user.check_password("secret123")
    assert user.is_active is True
    assert user.is_staff is False
    assert user.is_superuser is False


def test_user_email_is_unique():
    User = get_user_model()
    User.objects.create_user(email="person@example.com", password="secret123")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.create_user(email="PERSON@example.com", password="secret123")


def test_create_user_requires_email():
    User = get_user_model()

    with pytest.raises(ValueError, match="email field must be set"):
        User.objects.create_user(email="", password="secret123")


def test_superuser_creation_sets_required_flags():
    User = get_user_model()

    user = User.objects.create_superuser(email="admin@example.com", password="secret123")

    assert user.email == "admin@example.com"
    assert user.check_password("secret123")
    assert user.is_staff is True
    assert user.is_superuser is True


def test_superuser_rejects_invalid_staff_flag():
    User = get_user_model()

    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(
            email="admin@example.com",
            password="secret123",
            is_staff=False,
        )
