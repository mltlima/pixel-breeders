# Pixel Breeders File Manager

Backend foundation for the Pixel Breeders File Manager technical assessment.

## Phase 4 Status

This repository currently contains:

- Docker Compose services for Django, placeholder frontend, PostgreSQL, Redis, MinIO, and MinIO bucket setup.
- A Django 5.2 backend with Django REST Framework.
- PostgreSQL configured from `DATABASE_URL`.
- A custom email-based user model configured as `AUTH_USER_MODEL = "accounts.User"`.
- A public backend health endpoint at `GET /api/health/`.
- Session-based authentication endpoints under `/api/auth/`.
- CSRF protection for unsafe auth methods.
- CORS credentials configuration for a future React frontend at `http://localhost:5173`.
- A private MinIO/S3-compatible storage service abstraction in the Django backend.
- UUID-based object key generation that never uses original filenames as storage paths.
- Backend tests using pytest and pytest-django.

File upload, download, deletion, file metadata models, Redis caching, React, and frontend screens are intentionally deferred to later phases.

## Quick Start

Prerequisites:

- Docker Desktop or a running Docker daemon.
- Docker Compose v2.

Create a local environment file from the safe development example:

```powershell
Copy-Item .env.example .env
```

Validate the Compose configuration:

```powershell
docker compose config
```

Start the infrastructure:

```powershell
docker compose up --build
```

Start only the backend and PostgreSQL:

```powershell
docker compose up --build backend postgres
```

Run migrations:

```powershell
docker compose run --rm backend python manage.py migrate
```

Run backend tests:

```powershell
docker compose run --rm backend pytest
```

Run the optional MinIO storage integration smoke test:

```powershell
docker compose up -d minio minio-init
docker compose run --rm -e RUN_MINIO_STORAGE_INTEGRATION=1 backend pytest files/tests/test_storage_integration.py -m integration
```

Check the backend health endpoint:

```powershell
curl.exe http://localhost:8000/api/health/
```

In another terminal, inspect the services:

```powershell
docker compose ps
docker compose logs minio-init
```

Stop the stack:

```powershell
docker compose down
```

## Services

| Service | Purpose | Local Port |
| --- | --- | --- |
| `backend` | Django REST backend | `8000` |
| `frontend` | Placeholder container for future React app work | Reserved `5173` |
| `postgres` | PostgreSQL database | `5432` |
| `redis` | Redis cache | `6379` |
| `minio` | Private S3-compatible object storage | API `9000`, console `9001` |
| `minio-init` | Creates the private MinIO bucket automatically | none |

The MinIO bucket is created from `MINIO_BUCKET_NAME` and anonymous access is disabled with `mc anonymous set none`.

## Environment

`.env.example` contains safe local development defaults only. Copy it to `.env` for local runs. The `.env` file is ignored by Git and must not be committed.

If any default port is already in use, edit `.env` locally before starting Compose.

The backend requires:

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DATABASE_URL`
- `CORS_ALLOWED_ORIGINS`
- `CSRF_TRUSTED_ORIGINS`
- `MINIO_ENDPOINT_URL`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`
- `MINIO_BUCKET_NAME`
- `MINIO_USE_SSL`

`DATABASE_URL` is the only database configuration source. There is no SQLite fallback.

For local development, `.env.example` sets `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` to `http://localhost:5173`. Do not use wildcard CORS origins with credentialed session cookies.

## Backend API

### Health

```http
GET /api/health/
```

Response:

```json
{
  "status": "ok",
  "service": "backend"
}
```

The health endpoint is public and does not depend on PostgreSQL, Redis, or MinIO.

### Authentication

Authentication uses Django sessions with an HttpOnly `sessionid` cookie and CSRF protection. Browser clients should first call the CSRF endpoint, then send `X-CSRFToken` on unsafe requests while preserving cookies.

```http
GET /api/auth/csrf/
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/logout/
GET /api/auth/me/
```

Register and login accept JSON bodies:

```json
{
  "email": "person@example.com",
  "password": "strong-passphrase-123"
}
```

Authenticated user responses expose only:

```json
{
  "id": 1,
  "email": "person@example.com"
}
```

Invalid login attempts return a generic error. Password hashes, staff flags, permissions, groups, and tokens are never returned.

## Backend Storage Service

The backend contains an internal storage abstraction at `files.services.storage`.
It builds S3-compatible clients lazily, reads MinIO settings from environment
variables, and exposes helpers for bucket access checks, UUID-based key
generation, object upload, streaming reads, deletion, and metadata reads.

This storage service is not exposed through public API endpoints yet. The MinIO
bucket remains private, and this phase does not generate presigned URLs.

## Backend Development Commands

Build the backend image:

```powershell
docker compose build backend
```

Create migrations after model changes:

```powershell
docker compose run --rm backend python manage.py makemigrations
```

Check for missing migrations:

```powershell
docker compose run --rm backend python manage.py makemigrations --check --dry-run
```

Run Django checks:

```powershell
docker compose run --rm backend python manage.py check
```

Run tests:

```powershell
docker compose run --rm backend pytest
```

Run only storage tests:

```powershell
docker compose run --rm backend pytest files/tests
```

## Current Limitations

- No file upload, listing, download, deletion, or preview yet.
- No file metadata models or migrations yet.
- No public file API uses the storage service yet.
- No Redis cache integration yet.
- No React application yet.

## Image Versions

Current development image versions:

- `postgres:16.14-alpine`
- `redis:7.4.9-alpine`
- `minio/minio:RELEASE.2025-09-07T16-13-09Z`
- `minio/mc:RELEASE.2025-08-13T08-35-41Z`
- `python:3.12-slim`
- `alpine:3.20.10` for the frontend placeholder

These can be updated after validation if a later phase needs a newer runtime.
