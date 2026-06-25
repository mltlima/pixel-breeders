# Pixel Breeders File Manager

Backend foundation for the Pixel Breeders File Manager technical assessment.

## Phase 6 Status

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
- File metadata models for uploaded assets and versions.
- Authenticated validated upload endpoint at `POST /api/files/`.
- Authenticated file list, detail, streaming download, inline preview, and soft delete endpoints under `/api/files/`.
- Backend tests using pytest and pytest-django.

Redis caching, React, and frontend screens are intentionally deferred to later phases.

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

Start the backend, PostgreSQL, and MinIO services needed for file workflows:

```powershell
docker compose up --build backend postgres minio minio-init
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
- `MAX_UPLOAD_SIZE_MB`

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

### Files

File endpoints require an authenticated Django session. Unsafe browser requests also require CSRF protection. Upload requests must use `multipart/form-data` with a single `file` field.

```http
GET /api/files/
POST /api/files/
GET /api/files/{id}/
GET /api/files/{id}/download/
GET /api/files/{id}/preview/
DELETE /api/files/{id}/
```

Successful uploads return metadata for the created file and its first version:

```json
{
  "id": "file-asset-uuid",
  "original_filename": "report.pdf",
  "mime_type": "application/pdf",
  "size": 12345,
  "current_version_number": 1,
  "uploaded_at": "2026-06-25T00:00:00Z",
  "updated_at": "2026-06-25T00:00:00Z",
  "version": {
    "id": "file-version-uuid",
    "version_number": 1,
    "mime_type": "application/pdf",
    "size": 12345,
    "uploaded_at": "2026-06-25T00:00:00Z",
    "checksum_sha256": "sha256-hex"
  }
}
```

The upload API accepts `.png`, `.jpg`, `.pdf`, and `.txt` files up to `MAX_UPLOAD_SIZE_MB` and performs extension, MIME, empty-file, size, and basic content-signature checks. Responses never expose MinIO credentials, bucket URLs, public URLs, or internal storage keys.

Storage keys and user ownership are persisted internally, but storage keys are not exposed through API responses to avoid leaking private storage implementation details.

File list and detail responses expose metadata only:

```json
{
  "id": "file-asset-uuid",
  "original_filename": "report.pdf",
  "mime_type": "application/pdf",
  "size": 12345,
  "current_version_number": 1,
  "uploaded_at": "2026-06-25T00:00:00Z",
  "updated_at": "2026-06-25T00:00:00Z"
}
```

`GET /api/files/` returns a JSON array of the current user's non-deleted files. `GET /api/files/{id}/` returns one owned, non-deleted file or `404`.

`GET /api/files/{id}/download/` streams the current version through Django with `Content-Disposition: attachment`. `GET /api/files/{id}/preview/` streams supported PNG, JPG, PDF, and TXT files inline with `Content-Disposition: inline`. Unsupported preview types return `415`.

`DELETE /api/files/{id}/` soft-deletes the current user's file and returns `204 No Content`. Deleted files are hidden from list/detail/download/preview/delete. Cross-user, missing, and deleted files return `404` where possible to avoid leaking existence.

## Backend Storage Service

The backend contains an internal storage abstraction at `files.services.storage`.
It builds S3-compatible clients lazily, reads MinIO settings from environment
variables, and exposes helpers for bucket access checks, UUID-based key
generation, object upload, streaming reads, deletion, and metadata reads.

The file endpoints use this storage service internally. The MinIO bucket
remains private, downloads and previews stream through Django, and this phase
does not generate presigned URLs.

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

Apply migrations:

```powershell
docker compose run --rm backend python manage.py migrate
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

- File upload, listing, detail, streaming download, inline preview, and soft delete exist.
- Version upload/history and expiring access URLs do not yet exist.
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
