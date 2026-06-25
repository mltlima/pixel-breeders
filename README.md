# Pixel Breeders File Manager

Backend foundation for the Pixel Breeders File Manager technical assessment.

## Phase 2 Status

This repository currently contains:

- Docker Compose services for Django, placeholder frontend, PostgreSQL, Redis, MinIO, and MinIO bucket setup.
- A Django 5.2 backend with Django REST Framework.
- PostgreSQL configured from `DATABASE_URL`.
- A custom email-based user model configured as `AUTH_USER_MODEL = "accounts.User"`.
- A public backend health endpoint at `GET /api/health/`.
- Backend tests using pytest and pytest-django.

Authentication endpoints, file upload, download, deletion, MinIO integration from Django, React, and frontend features are intentionally deferred to later phases.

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

`DATABASE_URL` is the only database configuration source. There is no SQLite fallback.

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

## Current Limitations

- No register, login, logout, or current-user endpoint yet.
- No file upload, listing, download, deletion, or preview yet.
- No Django MinIO integration yet.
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
