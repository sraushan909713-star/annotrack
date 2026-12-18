# AnnoTrack

A REST API for tracking **annotation work on driving footage**. Reviewers create batches of scenes, annotators work on them, and media files upload **straight to Amazon S3** through short-lived presigned URLs.

Built with Flask, PostgreSQL, Docker and AWS. It has full test coverage and runs CI on every pull request.

![CI](https://github.com/sraushan909713-star/annotrack/actions/workflows/ci.yml/badge.svg)

---

## Features

- **Batches and scenes**: full CRUD, filters by status, and cascade delete (deleting a batch deletes its scenes).
- **Auth with roles**: register and log in with a JWT access token. There are two roles:
  - `annotator` can read batches and add scenes.
  - `reviewer` can also create, edit and delete batches. Anyone else gets `403`.
- **Validation**: Marshmallow schemas reject bad input with `400`. Database constraints are the last line of defence, and duplicates return `409`.
- **JSON errors everywhere**: no HTML error pages, even for 404, 405 or 500.
- **Swagger docs** at `/docs`, generated from the code by flask-smorest.
- **Direct-to-S3 uploads**: the API signs a 5-minute upload link, and the file never passes through our server.
- **Event-driven processing**: an AWS Lambda function runs on every new upload and logs it to CloudWatch.

## Architecture

```
                    ┌──────────────────────── Docker ────────────────────────┐
 Client  ── HTTP ──►│  gunicorn ─► Flask app (create_app)                    │
 (Swagger/          │               ├─ blueprints: auth, batches, scenes     │
  React)            │               ├─ Marshmallow schemas (validate)        │
                    │               ├─ JWT + role_required (who can do what) │
                    │               └─ SQLAlchemy models ──────────────────┐ │
                    └──────────────────────────────────────────────────────┼─┘
                                                                           ▼
                                                     PostgreSQL (Docker locally, RDS on AWS)

 Upload flow:
 1. Client ── POST /upload-url ──► API checks the file type and signs a URL (no AWS call)
 2. Client ── PUT file ─────────► S3 bucket            (the server never touches the file)
 3. S3 ── "object created" ─────► Lambda ──► CloudWatch Logs
```

## Tech stack

| Area | Tools |
|---|---|
| API | Python 3.14, Flask 3, flask-smorest (OpenAPI/Swagger), Marshmallow |
| Data | SQLAlchemy 2, Flask-Migrate (Alembic), PostgreSQL (SQLite for quick local runs) |
| Auth | Flask-JWT-Extended, Werkzeug password hashing |
| Testing | pytest, pytest-cov (100% coverage, CI fails below 90%) |
| DevOps | Docker, Docker Compose, gunicorn, GitHub Actions |
| AWS | S3 (presigned PUT), IAM (least-privilege user and EC2 instance role), EC2, RDS, Lambda, CloudWatch |

## API endpoints

| Method | Path | Who |
|---|---|---|
| GET | `/health` | anyone |
| POST | `/api/auth/register` | anyone |
| POST | `/api/auth/login` | anyone, returns `access_token` |
| GET | `/api/auth/me` | logged in |
| GET | `/api/batches?status=open` | logged in |
| POST | `/api/batches` | reviewer |
| GET | `/api/batches/<id>` | logged in |
| PATCH | `/api/batches/<id>` | reviewer |
| DELETE | `/api/batches/<id>` | reviewer |
| POST | `/api/batches/<id>/scenes` | logged in |
| GET | `/api/batches/<id>/scenes?status=pending` | logged in |
| POST | `/api/batches/<id>/scenes/<scene_id>/upload-url` | logged in |

Full request and response shapes are on the Swagger page at `/docs`.

## Run it locally

### Option A: Docker (API + PostgreSQL)

```bash
cp .env.example .env          # make your own settings file, then edit the secrets
docker compose up --build     # build the image and start the api + db containers
```

Open http://localhost:5001/docs.

### Option B: plain Python (SQLite)

```bash
python3 -m venv .venv && source .venv/bin/activate   # create and enter a virtual env
pip install -r requirements-dev.txt                  # install app + test tools
cp .env.example .env                                 # settings file
flask db upgrade                                     # create the tables
flask run                                            # start the dev server on port 5001
```

### Run the tests

```bash
python -m pytest              # runs all tests with a coverage report
```

## Design decisions (and why)

- **App factory (`create_app`)**: tests build their own app with test settings, and there is no global state.
- **Presigned URLs instead of uploading through Flask**: big videos would block gunicorn workers and double the bandwidth. Signing happens locally, so it's fast and free.
- **Roles checked in a decorator**: `@role_required("reviewer")` keeps the permission rules in one place.
- **Validation in two layers**: the schema gives a friendly `400`, and database constraints catch anything that slips through (such as a race on a unique name, which returns `409`).
- **IAM least privilege**: the app's identity can only `PutObject`/`GetObject` on one bucket. On EC2 it uses an instance role, so no keys are stored on the server.
- **Lambda for upload events**: it runs only when a file arrives, so it costs nothing while idle. The API itself stays on a container because its traffic is steady.

## Roadmap

- Save the uploaded S3 key on the Scene (migration).
- Pagination and status transition rules.
- React + TypeScript frontend hosted on S3 + CloudFront.
