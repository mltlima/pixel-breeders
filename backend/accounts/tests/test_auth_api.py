import json

import pytest
from django.contrib.auth import get_user_model
from django.test import Client


pytestmark = pytest.mark.django_db


def csrf_client():
    return Client(enforce_csrf_checks=True)


def get_csrf_token(client):
    response = client.get("/api/auth/csrf/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert "csrftoken" in response.cookies
    assert response.json()["csrfToken"]

    return response.cookies["csrftoken"].value


def post_json(client, path, data, csrf_token=None):
    headers = {"HTTP_HOST": "localhost"}

    if csrf_token is not None:
        headers["HTTP_X_CSRFTOKEN"] = csrf_token

    return client.post(
        path,
        data=json.dumps(data),
        content_type="application/json",
        **headers,
    )


def test_csrf_endpoint_sets_csrftoken(client):
    response = client.get("/api/auth/csrf/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert "csrftoken" in response.cookies
    assert response.json()["csrfToken"]


def test_register_succeeds_with_valid_csrf():
    client = csrf_client()
    token = get_csrf_token(client)

    response = post_json(
        client,
        "/api/auth/register/",
        {"email": "Person@Example.COM", "password": "strong-passphrase-123"},
        csrf_token=token,
    )

    assert response.status_code == 201
    data = response.json()
    assert set(data) == {"id", "email"}
    assert data["email"] == "person@example.com"
    assert "sessionid" in response.cookies
    assert response.cookies["sessionid"]["httponly"]


def test_register_fails_without_csrf():
    client = csrf_client()

    response = post_json(
        client,
        "/api/auth/register/",
        {"email": "person@example.com", "password": "strong-passphrase-123"},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "CSRF verification failed."}
    assert get_user_model().objects.count() == 0


def test_register_normalizes_email():
    client = csrf_client()
    token = get_csrf_token(client)

    response = post_json(
        client,
        "/api/auth/register/",
        {"email": "Person@Example.COM", "password": "strong-passphrase-123"},
        csrf_token=token,
    )

    assert response.status_code == 201
    assert get_user_model().objects.get().email == "person@example.com"


def test_register_rejects_duplicate_email_including_different_casing():
    User = get_user_model()
    User.objects.create_user(email="person@example.com", password="strong-passphrase-123")
    client = csrf_client()
    token = get_csrf_token(client)

    response = post_json(
        client,
        "/api/auth/register/",
        {"email": "PERSON@example.com", "password": "strong-passphrase-123"},
        csrf_token=token,
    )

    assert response.status_code == 400
    assert response.json() == {
        "errors": {"email": ["A user with this email already exists."]}
    }
    assert User.objects.count() == 1


def test_register_hashes_password():
    client = csrf_client()
    token = get_csrf_token(client)
    raw_password = "strong-passphrase-123"

    response = post_json(
        client,
        "/api/auth/register/",
        {"email": "person@example.com", "password": raw_password},
        csrf_token=token,
    )

    user = get_user_model().objects.get(email="person@example.com")

    assert response.status_code == 201
    assert user.password != raw_password
    assert user.check_password(raw_password)


def test_login_succeeds_with_valid_credentials_and_csrf():
    User = get_user_model()
    User.objects.create_user(email="person@example.com", password="strong-passphrase-123")
    client = csrf_client()
    token = get_csrf_token(client)

    response = post_json(
        client,
        "/api/auth/login/",
        {"email": "PERSON@example.com", "password": "strong-passphrase-123"},
        csrf_token=token,
    )

    assert response.status_code == 200
    assert response.json()["email"] == "person@example.com"
    assert "sessionid" in response.cookies

    me_response = client.get("/api/auth/me/", HTTP_HOST="localhost")
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "person@example.com"


def test_login_fails_generically_for_wrong_password_and_nonexistent_email():
    User = get_user_model()
    User.objects.create_user(email="person@example.com", password="strong-passphrase-123")
    client = csrf_client()
    token = get_csrf_token(client)

    wrong_password_response = post_json(
        client,
        "/api/auth/login/",
        {"email": "person@example.com", "password": "wrong-password"},
        csrf_token=token,
    )
    nonexistent_response = post_json(
        client,
        "/api/auth/login/",
        {"email": "missing@example.com", "password": "strong-passphrase-123"},
        csrf_token=token,
    )

    assert wrong_password_response.status_code == 400
    assert nonexistent_response.status_code == 400
    assert wrong_password_response.json() == {"detail": "Invalid email or password."}
    assert nonexistent_response.json() == {"detail": "Invalid email or password."}


def test_login_fails_without_csrf():
    get_user_model().objects.create_user(
        email="person@example.com",
        password="strong-passphrase-123",
    )
    client = csrf_client()

    response = post_json(
        client,
        "/api/auth/login/",
        {"email": "person@example.com", "password": "strong-passphrase-123"},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "CSRF verification failed."}


def test_me_returns_user_when_authenticated(client):
    user = get_user_model().objects.create_user(
        email="person@example.com",
        password="strong-passphrase-123",
    )
    client.force_login(user)

    response = client.get("/api/auth/me/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.json() == {"id": user.id, "email": "person@example.com"}


def test_me_returns_401_when_anonymous(client):
    response = client.get("/api/auth/me/", HTTP_HOST="localhost")

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication credentials were not provided."}


def test_logout_clears_session():
    user = get_user_model().objects.create_user(
        email="person@example.com",
        password="strong-passphrase-123",
    )
    client = csrf_client()
    token = get_csrf_token(client)
    client.force_login(user)

    response = client.post(
        "/api/auth/logout/",
        HTTP_HOST="localhost",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 204
    assert client.get("/api/auth/me/", HTTP_HOST="localhost").status_code == 401


def test_health_endpoint_remains_public(client):
    response = client.get("/api/health/", HTTP_HOST="localhost")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "backend"}


def test_cors_allows_local_frontend_origin_with_credentials(client):
    response = client.get(
        "/api/health/",
        HTTP_HOST="localhost",
        HTTP_ORIGIN="http://localhost:5173",
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"
