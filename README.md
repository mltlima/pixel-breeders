# Pixel Breeders File Manager

Infrastructure foundation for the Pixel Breeders File Manager technical assessment.

## Phase 1 Status

This repository currently contains infrastructure only:

- Docker Compose services for placeholder backend and frontend containers.
- PostgreSQL for future metadata storage.
- Redis for future cache work.
- Private MinIO object storage with automatic bucket creation.

There are no application features in this phase. Django, React, authentication, file upload, APIs, and UI work are intentionally deferred to later phases.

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
| `backend` | Placeholder container for future Django API work | Reserved `8000` |
| `frontend` | Placeholder container for future React app work | Reserved `5173` |
| `postgres` | PostgreSQL database | `5432` |
| `redis` | Redis cache | `6379` |
| `minio` | Private S3-compatible object storage | API `9000`, console `9001` |
| `minio-init` | Creates the private MinIO bucket automatically | none |

The MinIO bucket is created from `MINIO_BUCKET_NAME` and anonymous access is disabled with `mc anonymous set none`.

## Environment

`.env.example` contains safe local development defaults only. Copy it to `.env` for local runs. The `.env` file is ignored by Git and must not be committed.

If any default port is already in use, edit `.env` locally before starting Compose.

## Image Versions

Phase 1 pins explicit development image versions:

- `postgres:16.14-alpine`
- `redis:7.4.9-alpine`
- `minio/minio:RELEASE.2025-09-07T16-13-09Z`
- `minio/mc:RELEASE.2025-08-13T08-35-41Z`
- `alpine:3.20.10`

These can be updated after validation if a later phase needs a newer runtime.
