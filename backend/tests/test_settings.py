from django.core.exceptions import ImproperlyConfigured

from config import settings as project_settings


def test_auth_user_model_is_configured(settings):
    assert settings.AUTH_USER_MODEL == "accounts.User"


def test_required_env_rejects_missing_values(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    try:
        project_settings.env_required("DATABASE_URL")
    except ImproperlyConfigured as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("DATABASE_URL should be required")
