# Pixel Breeders File Manager

Full-stack file manager built for the Pixel Breeders Junior Web Development technical assessment.

Users can register, sign in, keep a browser session, upload files to private MinIO storage, list only their own files, preview supported files, download through the backend, and soft-delete their own files.

## Stack

| Layer          | Technology                                                                         |
| -------------- | ---------------------------------------------------------------------------------- |
| Frontend       | React, TypeScript, Vite, React Router, TanStack Query, Axios, React Hook Form, Zod |
| Backend        | Python, Django 5.2, Django REST Framework                                          |
| Database       | PostgreSQL                                                                         |
| Object storage | MinIO, S3-compatible API through boto3                                             |
| Infrastructure | Docker Compose                                                                     |
| Tests          | pytest, pytest-django, Vitest, Testing Library                                     |

## Quick Start

Prerequisites:

- Docker Desktop or a running Docker daemon.
- Docker Compose v2.

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Start the full application:

```powershell
docker compose up --build
```

For a completely clean local run, including fresh Docker volumes, database data, and MinIO objects:

```powershell
docker compose down -v
Copy-Item .env.example .env -Force
docker compose up --build
```

Open the frontend:

```text
http://localhost:5173
```

Useful local URLs:

- Frontend: `http://localhost:5173`
- Backend healthcheck: `http://localhost:8000/api/health/`
- MinIO console: `http://localhost:9001`

The app has no required seed command. Create users from the register screen and upload files through the dashboard.

## Architecture

```text
Browser
  |
  | React + Axios
  | withCredentials=true
  | X-CSRFToken on unsafe requests
  v
Django REST API
  |-- session auth + CSRF
  |-- ownership checks
  |-- upload validation
  |-- Redis file-list metadata cache
  |-- streaming preview/download
  |
  +--> PostgreSQL
  |      users, file assets, file versions, soft-delete metadata
  |
  +--> Redis
  |      per-user file-list metadata cache only
  |
  +--> MinIO private bucket
         UUID-based object keys, no public bucket access
```

Docker Compose services:

| Service      | Purpose                                    | Local Port                 |
| ------------ | ------------------------------------------ | -------------------------- |
| `frontend`   | Vite React app                             | `5173`                     |
| `backend`    | Django REST API                            | `8000`                     |
| `postgres`   | PostgreSQL database                        | `5432`                     |
| `minio`      | Private object storage                     | API `9000`, console `9001` |
| `minio-init` | Creates the private bucket automatically   | none                       |
| `redis`      | Optional per-user file-list metadata cache | `6379`                     |

`backend` waits for healthy PostgreSQL and successful MinIO bucket initialization before starting. The MinIO bucket is created from `MINIO_BUCKET_NAME` and anonymous access is disabled with `mc anonymous set none`.

## Environment

`.env.example` contains safe local development defaults. Copy it to `.env` for local runs. `.env` is ignored by Git and must not be committed.

Important variables:

- `VITE_API_BASE_URL`: frontend API base URL, default `http://localhost:8000/api`
- `DATABASE_URL`: PostgreSQL connection used by Django
- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`
- `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`
- `MINIO_ENDPOINT_URL`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET_NAME`, `MINIO_USE_SSL`
- `MAX_UPLOAD_SIZE_MB`
- `EXPIRING_DOWNLOAD_LINK_TTL_SECONDS`
- `REDIS_URL`, `FILE_LIST_CACHE_TTL_SECONDS`

For local development, CORS and CSRF trusted origins are set to `http://localhost:5173`. Do not use wildcard CORS origins with credentialed session cookies.

## Implemented Features

- Email/password registration and login.
- Persistent browser session with Django session cookies.
- Logout and authenticated `/me` session hydration.
- Protected React routes.
- File upload through the frontend with progress feedback.
- Client-side and backend validation for:
  - max size: 10MB
  - allowed types: `.png`, `.jpg`, `.pdf`, `.txt`
  - MIME type and basic content signature checks
- File list showing original filename, type, size, and upload date.
- File detail/preview modal.
- PNG/JPG image preview.
- PDF inline preview.
- TXT preview.
- Streaming download through the Django backend.
- Authenticated temporary download links.
- Delete confirmation and backend soft delete.
- Per-user ownership checks for list, detail, preview, download, and delete.
- Redis-backed per-user file-list metadata cache.
- Private MinIO bucket with UUID-based storage keys.
- Backend and frontend tests.
- Docker Compose one-command local run.
- Production Docker Compose deployment with Caddy HTTPS.

## Not Implemented / Postponed

These bonus items were intentionally postponed to keep the required full-stack assessment polished and explainable:

- File version upload/history UI and API expansion beyond the current internal `FileVersion` model.
- Public share links.
- Virus scanning.

## API Summary

Base URL: `/api`.

Authentication:

```http
GET  /auth/csrf/
POST /auth/register/
POST /auth/login/
POST /auth/logout/
GET  /auth/me/
```

Files:

```http
GET    /files/
POST   /files/
GET    /files/{id}/
GET    /files/{id}/download/
POST   /files/{id}/download-link/
GET    /files/{id}/download-link/?token=...
GET    /files/{id}/preview/
DELETE /files/{id}/
```

Upload uses `multipart/form-data` with a single `file` field. File responses expose user-facing metadata only.

Expiring download links are authenticated temporary owner links. The `POST` endpoint creates a signed link using the configured TTL, and the `GET` endpoint still requires the file owner's active session before streaming the file.

Storage keys and user ownership are persisted internally, but storage keys are not exposed through API responses to avoid leaking private storage implementation details.

Cross-user, missing, invalid, and deleted files return `404` where possible to avoid leaking whether another user's file exists.

## Security Decisions

- Auth uses Django session cookies, not JWT.
- No auth token is stored in `localStorage` or `sessionStorage`.
- Axios uses `withCredentials: true` so browser cookies are sent to the API.
- Unsafe requests send `X-CSRFToken`.
- CSRF tokens are read from cookies at request time; the frontend does not keep a stale token in React state.
- Original filenames are stored as metadata only and are never used as storage paths.
- MinIO object keys are UUID-based.
- The MinIO bucket remains private; downloads and previews go through Django.
- File ownership is checked inside backend queries before detail, preview, download, and delete.
- Temporary download links are authenticated owner links, not public bearer/share links.
- Possessing a temporary download URL is not enough; anonymous users receive `401` and other authenticated users receive `404`.
- Temporary download links stream through Django and never expose MinIO URLs, bucket names, storage keys, or storage internals.
- This is safer than public bearer links because the signed URL is both time-limited and bound to the owner's authenticated session.
- Redis caches only serialized `GET /api/files/` metadata per authenticated user.
- Redis does not store file bytes, preview/download streams, storage keys, or authorization decisions.
- PostgreSQL remains the source of truth; Redis outages should not break file list, upload, or delete.
- Uploads are validated on both frontend and backend.
- Deletes are soft deletes with `deleted_at` and `deleted_by` metadata.
- Passwords use Django's standard password hashing.

## Development Commands

Validate Compose:

```powershell
docker compose config
```

Start everything:

```powershell
docker compose up --build
```

Backend checks:

```powershell
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend pytest
```

Frontend checks:

```powershell
docker compose exec frontend npm run test
docker compose exec frontend npm run build
```

Frontend combined check:

```powershell
docker compose exec frontend npm run check
```

Optional MinIO storage smoke test:

```powershell
docker compose run --rm -e RUN_MINIO_STORAGE_INTEGRATION=1 backend pytest files/tests/test_storage_integration.py -m integration
```

Stop containers:

```powershell
docker compose down
```

## Production Deploy

The production deployment targets a DigitalOcean Docker Droplet and uses Caddy for HTTPS.

Current demo host:

```text
https://64-227-30-159.sslip.io
```

Production services:

- `caddy`: serves the built React app and proxies `/api/*` to Django.
- `backend`: Django served by Gunicorn.
- `postgres`: private Docker-network database.
- `redis`: private Docker-network metadata cache.
- `minio`: private Docker-network object storage.
- `minio-init`: creates the private bucket and disables anonymous access.

Production start command:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Production env setup:

```bash
cp .env.production.example .env
nano .env
```

Use strong unique values for `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `MINIO_ROOT_USER`, and `MINIO_ROOT_PASSWORD`. Do not expose Postgres, Redis, or MinIO ports publicly.

## Manual QA Checklist

Use this before submitting:

- `docker compose up --build` starts the full stack.
- Register a new user.
- Refresh the browser and confirm the session persists.
- Logout, then login again.
- Upload PNG, JPG, PDF, and TXT files.
- Confirm upload progress and success messages.
- Confirm uploaded files appear in the list.
- Preview PNG/JPG/PDF/TXT.
- Download a file and confirm it opens.
- Copy a temporary download link, open it in the same authenticated session, and confirm it downloads.
- Logout and confirm the copied temporary link returns `401`.
- Login as a different user and confirm the copied temporary link returns `404`.
- Delete a file and confirm it disappears from the list.
- Try an unsupported file type such as `.exe`.
- Try a file larger than 10MB.
- Create a second user and confirm the first user's files are not visible.
- Confirm browser storage does not contain JWT/localStorage auth tokens.
- Confirm unsafe API requests include `X-CSRFToken`.
- Confirm API responses do not expose storage keys.

## Troubleshooting

Port already in use:

- Change `BACKEND_PORT`, `FRONTEND_PORT`, `POSTGRES_PORT`, `MINIO_API_PORT`, or `MINIO_CONSOLE_PORT` in `.env`.

CSRF errors:

- Confirm the frontend is opened from `http://localhost:5173`.
- Confirm `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` match the frontend origin.
- After login/register, Django may rotate the CSRF token; the frontend reads the current cookie before unsafe requests.

Upload fails:

- Confirm MinIO is healthy with `docker compose ps`.
- Check `docker compose logs minio-init` and confirm the bucket is private and initialized.
- Confirm file type and size match the allowed rules.

Database issues:

- Confirm `DATABASE_URL` points to the Compose `postgres` service.
- Run `docker compose logs postgres`.

Redis cache issues:

- Redis is a performance bonus for per-user file-list metadata, not a required source of truth.
- If Redis is down, core file workflows should continue from PostgreSQL.
- Run `docker compose logs redis` if repeated dashboard list loads seem slower than expected.

Clean local generated files:

```powershell
docker compose down
Remove-Item -Recurse -Force frontend\dist -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force backend\.pytest_cache -ErrorAction SilentlyContinue
```

## AI Usage

AI assistance was used as a development aid for planning, implementation review, documentation structure, and validation checklists. The final code and technical decisions were reviewed and validated locally through Docker, backend tests, frontend tests, production build, and manual end-to-end workflows.
