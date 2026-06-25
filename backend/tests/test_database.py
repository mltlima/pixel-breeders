import pytest
from django.db import connection


pytestmark = pytest.mark.django_db


def test_database_engine_uses_postgresql(settings):
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"


def test_database_connection_smoke():
    connection.ensure_connection()

    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        result = cursor.fetchone()

    assert result == (1,)
