from django.core.exceptions import ImproperlyConfigured

from config import settings as project_settings


def test_auth_user_model_is_configured(settings):
    assert settings.AUTH_USER_MODEL == "accounts.User"


def test_session_auth_cookie_settings_are_configured(settings):
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.CSRF_COOKIE_HTTPONLY is False
    assert settings.SESSION_COOKIE_SAMESITE == "Lax"
    assert settings.CSRF_COOKIE_SAMESITE == "Lax"
    assert settings.SESSION_COOKIE_SECURE == (not project_settings.DEBUG)
    assert settings.CSRF_COOKIE_SECURE == (not project_settings.DEBUG)


def test_cors_and_csrf_origins_are_environment_configured(settings):
    assert settings.CORS_ALLOW_CREDENTIALS is True
    assert "http://localhost:5173" in settings.CORS_ALLOWED_ORIGINS
    assert "http://localhost:5173" in settings.CSRF_TRUSTED_ORIGINS
    assert "*" not in settings.CORS_ALLOWED_ORIGINS


def test_minio_settings_are_environment_configured(settings):
    assert settings.MINIO_ENDPOINT_URL
    assert settings.MINIO_ACCESS_KEY
    assert settings.MINIO_SECRET_KEY
    assert settings.MINIO_BUCKET_NAME
    assert isinstance(settings.MINIO_USE_SSL, bool)


def test_upload_size_setting_is_environment_configured(settings):
    assert settings.MAX_UPLOAD_SIZE_MB == 10


def test_required_env_rejects_missing_values(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    try:
        project_settings.env_required("DATABASE_URL")
    except ImproperlyConfigured as exc:
        assert "DATABASE_URL" in str(exc)
    else:
        raise AssertionError("DATABASE_URL should be required")
