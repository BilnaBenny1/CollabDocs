---
title: CollabDocs
emoji: 📝
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
---

# CollabDocs

CollabDocs is a lightweight document workspace built for the Ajaia LLC AI-Native Full Stack Developer take-home assignment. Users can create and edit rich-text documents, import supported files, and share documents with other seeded users as editors or viewers.

## What is implemented

- Login and current-user lookup using bearer JWTs; two demo users are created when the database is initialized.
- Owned and shared document lists, title search, document creation, retrieval, title changes, and owner-only deletion.
- Tiptap editing with bold, italic, underline, headings, and ordered and bulleted lists.
- Debounced content autosave (about 800 ms after the last edit), with saving, saved, and failure states.
- Owner-controlled sharing with an existing user by email; owners can assign Editor or Viewer access, list collaborators, update permission, and revoke access.
- Import of `.txt`, `.md`, `.docx`, and `.pdf` files, with a 2 MiB maximum uploaded file size.
- Responsive dashboard and document editor.

This MVP does not implement user registration, password recovery, real-time co-editing, version history, comments, or document export.

## Technology

- Frontend: React 18, Vite, Tailwind CSS, React Router, Tiptap, Axios.
- Backend: Python, FastAPI, SQLAlchemy 2, SQLite, Pydantic 2, PyJWT, Argon2.
- Import: `python-docx` for Word documents and `pypdf` for PDFs.
- Tests: pytest and FastAPI TestClient using a separate in-memory SQLite database.
- Deployment configuration: multi-stage Dockerfile intended for a Hugging Face Docker Space.

## Requirements

- Python 3.12 or newer.
- Node.js 20 or newer with npm.
- Docker Desktop or another Docker engine only if you want to build and run the container.

## Run locally (Windows PowerShell)

Run commands in the order shown. Start the backend and frontend in **separate terminals**, and keep both terminals running.

### 1. Install and start the backend

From the project root:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
```

Edit `backend\.env` and set a private `JWT_SECRET_KEY`, `BILNA_DEMO_PASSWORD`, and `ANJALI_DEMO_PASSWORD` before the first startup. Demo passwords are required when the accounts are first seeded; do not commit this file or share its contents. For local development only, if the JWT key is not set, the backend creates an ignored `backend\.local_jwt_secret` file that stays stable across reloads. Production requires `JWT_SECRET_KEY` to be set explicitly.

Start the backend from the `backend` directory:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env
```

If your terminal prompt already ends in `\CollabDocs\backend>`, do not run `Set-Location backend` again. The API is at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`; health check is `http://localhost:8000/api/health`.

The default SQLite database is `backend\collabdocs.db` when the server is started from the backend directory. The first startup creates the tables and seeds Bilna (`bilna@example.com`) and Anjali (`anjali@example.com`). Passwords must be set in the private environment before the accounts are first created; the example environment file leaves them blank. Existing seeded account passwords are not changed on later startups.

### 2. Install and start the frontend

Open a second terminal at the project root:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests to the backend on port 8000.

## Upload behavior and limitations

| Extension | Extraction |
|---|---|
| `.txt`, `.md` | UTF-8 text is split into editable paragraphs. Markdown syntax is kept as text, not rendered as formatting. |
| `.docx` | Paragraph and table text is extracted. Formatting is not preserved. Expanded DOCX archive content is capped at 20 MiB. |
| `.pdf` | Selectable page text is extracted. Formatting is not preserved. Scanned/image-only and password-protected PDFs are not supported; OCR is not implemented. |

All uploads are limited to **2 MiB** before extraction. Unsupported file extensions, invalid text encodings, malformed Word/PDF files, encrypted PDFs, and PDFs without selectable text are rejected with an error response.

## Authentication and permissions

Passwords are stored as Argon2 hashes. Login issues a signed JWT that expires after 12 hours. The frontend stores the token in browser local storage and sends it as a bearer token. A 401 response clears a stale token and returns the user to the login screen.

Document API routes require authentication. Login and `/api/health` are public; FastAPI API documentation and built frontend assets are also served without authentication. Owners can manage sharing and delete or rename documents. Editors can update content but cannot rename, share, revoke access, or delete. Viewers can only read. Unauthorized private-document requests return 404.

## API overview

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/api/auth/login` | Authenticate and issue a JWT |
| `GET` | `/api/auth/me` | Return the authenticated user |
| `GET`, `POST` | `/api/documents` | List owned documents / create a document |
| `GET` | `/api/documents/shared` | List documents shared with the user |
| `GET`, `PATCH`, `DELETE` | `/api/documents/{id}` | Retrieve, update, or owner-delete a document |
| `POST` | `/api/documents/upload` | Import TXT, Markdown, DOCX, or PDF |
| `GET`, `POST` | `/api/documents/{id}/shares` | List or add/update collaborators (owner only) |
| `DELETE` | `/api/documents/{id}/shares/{user_id}` | Revoke access (owner only) |
| `GET` | `/api/health` | Health check |

## Automated tests and checks

From the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest tests -q
```

The backend tests cover JWT secret configuration and persistence, login/current-user behavior, document creation/retrieval/update/deletion, private-document access, owner/editor/viewer sharing and revocation, and TXT/Markdown/DOCX/PDF upload validation and text extraction, including size limits and invalid or scanned PDFs. Tests use an in-memory SQLite database instead of the local application database.

Build the frontend from a second terminal:

```powershell
Set-Location frontend
npm run build
```

At the latest verification, all **14 backend tests passed**, and the production frontend build succeeded. A third-party AnyIO deprecation warning was reported by pytest. `npm audit` previously reported zero vulnerabilities; rerun it after dependency changes to check the current dependency tree. Automated browser tests are not part of the checked-in test suite.

## Docker and Hugging Face Spaces

The multi-stage Dockerfile builds the React app and serves its static output and the FastAPI API from the same container on port `7860`. The runtime uses a non-root account. SQLite is configured at `/data/collabdocs.db`; `compose.yaml` mounts a named `collabdocs-data` volume there. Keep the volume when stopping or removing the Compose service; deleting the volume deletes the database.

### Build and run with Docker Compose (PowerShell)

Run these commands from the project root:

```powershell
if (-not (Test-Path docker.env)) { Copy-Item docker.env.example docker.env }
notepad docker.env
```

Set a private, randomly generated `JWT_SECRET_KEY`, and choose unique `BILNA_DEMO_PASSWORD` and `ANJALI_DEMO_PASSWORD` values in `docker.env`. Do not commit or share the file. The Compose configuration refuses to start if a required value is missing. To generate a JWT signing value locally, run `python -c "import secrets; print(secrets.token_urlsafe(48))"` and put the output only in your private environment file.

Then build and start the container:

```powershell
docker compose --env-file docker.env up --build -d
docker compose --env-file docker.env ps
Invoke-RestMethod http://localhost:7860/api/health
```

Expected health response: `status: ok`. Open `http://localhost:7860` in a browser. To inspect startup output use `docker compose --env-file docker.env logs -f collabdocs`. Stop the service with `docker compose --env-file docker.env down`; this preserves the named database volume. Do not use `down --volumes` unless you intend to delete the stored database.

The Docker health check calls `/api/health`, which verifies both API responsiveness and a simple SQLite query. The image does not copy local `.env` files, virtual environments, node_modules, or the host's built frontend into its build context. It installs frontend dependencies from the lockfile and creates the production build inside the image. `docker compose config --quiet` was validated, but the image could not be built because the Docker daemon was unavailable.

### Hugging Face Spaces

The root README includes the Space metadata (`sdk: docker`, `app_port: 7860`). The existing multi-stage Dockerfile builds the frontend and runs FastAPI on `0.0.0.0:7860`; FastAPI serves both the app and the relative `/api` endpoints. The Dockerfile also defines a health check, and `/api/health` checks database connectivity. Hugging Face Docker Spaces do not use `compose.yaml`.

To deploy manually:

1. Create a new Space on Hugging Face and select **Docker** as its SDK. Choose its visibility deliberately: a public Space is accessible to anyone, while a private Space limits access to authorized Hugging Face users.
2. In the Space's **Settings → Variables and secrets**, add these as **Secrets** before the first app start:
   - `JWT_SECRET_KEY`: a long, randomly generated signing key.
   - `BILNA_DEMO_PASSWORD`: a unique password for the Bilna demo account.
   - `ANJALI_DEMO_PASSWORD`: a unique password for the Anjali demo account.
   
   Do not put secret values in the repository, README, Docker build arguments, or frontend. The app runs with `APP_ENV=production` and refuses to start without the JWT key; it also requires both demo passwords when it first creates those accounts. Changing a demo-password Secret later does not change an account already stored in the database.
3. If documents must survive Space restarts, create or select a Hugging Face Storage Bucket and attach it to the Space as a **read-write volume mounted at `/data`**. The app stores SQLite at `/data/collabdocs.db`. The named volume in `compose.yaml` is only for local Docker Compose and does not provide Hugging Face persistence. Without an attached persistent volume, data on the Space's ordinary disk can be lost when it restarts or stops.
4. Copy the project files into the Space repository, excluding local secrets and development artifacts such as `.env` files, `docker.env`, databases, virtual environments, `node_modules`, and `frontend/dist`. Commit and push the files to the Space's Git repository; Hugging Face then builds and starts the Docker image. Do not upload `.env` files or real user data.
5. In the Space **Settings**, confirm the app port is `7860`. Wait for the build to complete, open the Space URL, sign in with the demo account whose password you configured, and check `https://<space-host>/api/health` returns `{"status":"ok"}`.

The Dockerfile's `HEALTHCHECK` probes the same database-aware health endpoint. `JWT_SECRET_KEY` and the demo passwords are injected at runtime by Hugging Face; no build-time secrets are needed. Do not set `DATABASE_URL` to a different backend unless its SQLAlchemy driver is also installed and the database configuration is tested.

**SQLite and persistence limits:** Hugging Face Space disk is ephemeral. A read-write Storage Bucket mounted at `/data` is the documented way to retain files across restarts, but SQLite is a single-writer database and the app has no multi-instance coordination or migration framework. The bucket mount should be treated as a low-traffic demo persistence option, not a guarantee of production-grade transactional behavior under concurrent writes. For a production service, use a managed database such as PostgreSQL, add its SQLAlchemy driver, and validate migrations, backups, and concurrency before switching `DATABASE_URL`.

**Cost and access:** Hugging Face currently requires a PRO subscription for personal accounts (listed at **$9/month**) to create/run Docker Spaces on CPU Basic; CPU Basic compute itself is listed as free. Organization accounts use Team or Enterprise plans. Storage Bucket usage can incur separate storage charges; check [current Hugging Face pricing](https://huggingface.co/pricing) before attaching one. No GPU is required for CollabDocs. A separately managed database, if chosen, may have its own cost. Public Spaces expose the running app and source code; this MVP has only seeded demo accounts and no registration, password recovery, rate limiting, or production session-cookie/CSRF flow. Do not use it to store sensitive documents; prefer a private Space for an evaluation that must remain access-controlled.

No Space has been created, uploaded, or deployed as part of this preparation. No public deployment URL is available.

Docker is installed in the development environment, but its daemon was unavailable during the last check. Therefore, the image build and container runtime have **not** been verified here. The frontend production build was verified separately with `npm run build`.

## Project documentation

- [Architecture](docs/ARCHITECTURE.md)
- [AI-assisted workflow](docs/AI_WORKFLOW.md)
- [Submission summary](SUBMISSION.md)
- [Product requirements](docs/PRD.md)
