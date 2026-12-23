# CollabDocs architecture

## System overview

CollabDocs is a browser-based React single-page application with a FastAPI JSON API and SQLite persistence.

```text
Browser
  React + React Router + Tiptap
       │ Axios / JSON and multipart upload / bearer JWT
       ▼
  FastAPI routes and authorization checks
       │ SQLAlchemy ORM
       ▼
  SQLite: users, documents, document_shares
```

During local development, Vite serves the frontend on port 5173 and proxies `/api` to FastAPI on port 8000. In the Docker image, Vite first creates a production build; FastAPI then serves the static frontend and API from port 7860.

## Frontend

`frontend/src/main.jsx` mounts React, `BrowserRouter`, the authentication provider, and global styles. `App.jsx` defines the login route and protected dashboard/editor routes. The main pages are:

- `LoginPage.jsx`: collects the seeded user's email and password and displays authentication errors.
- `DashboardPage.jsx`: loads owned or shared documents, searches titles, creates documents, imports files, and offers owner-side deletion with confirmation.
- `EditorPage.jsx`: loads a Tiptap JSON document, provides formatting controls, changes an owner's title on blur, and schedules content saves.
- `ShareDialog.jsx`: lets owners grant Editor or Viewer access, inspect collaborators, update permission through re-sharing, and revoke access.

`AuthContext.jsx` restores the current user from the saved JWT and handles login/logout. `services/api.js` attaches the bearer token to Axios requests and clears stale authentication after a 401 response.

## Document editing and autosave

The editor uses Tiptap's StarterKit plus Underline. Its JSON representation is stored in the document content column. On editor changes, the frontend waits about 800 milliseconds before sending a `PATCH /api/documents/{id}` request. The UI reports editing, saving, saved, or failed states. If another edit occurs while a save is in flight, it schedules a follow-up save. Leaving the editor attempts to send content that differs from its last successfully saved value. This is ordinary request/response saving, not live co-editing; there is no conflict resolution or version history.

Titles are saved separately when the owner leaves the title input. The backend rejects blank titles and prevents editors/viewers from renaming.

## Backend and API

FastAPI creates the API, CORS middleware, health route, and route groups. Pydantic schemas validate login, document, sharing, and response values. Authentication routes handle login and current-user lookup. Document routes implement listing, create/read/update/delete and file import. Sharing routes restrict collaborator operations to document owners.

All document API operations require an authenticated user. Login and `/api/health` are public. FastAPI's `/docs` and `/openapi.json` and the served frontend static files are also accessible without a bearer token.

Private document IDs are not disclosed to unauthorized users: access checks respond as not found. The API, rather than the frontend's disabled controls, is the permission boundary.

## Database model

SQLAlchemy defines three tables:

- `users`: UUID-like string ID, name, unique indexed email, password hash, and creation timestamp.
- `documents`: ID, title, JSON content, owner foreign key, and creation/update timestamps.
- `document_shares`: ID, document and user foreign keys, permission (`editor` or `viewer`), and creation timestamp.

A unique constraint on `(document_id, user_id)` prevents duplicate shares. Foreign-key enforcement is enabled for SQLite. Relationships cascade when an owner or document is deleted. Tables are created at startup; a migration framework is not included.

## Authentication and secrets

Passwords are hashed and verified using Argon2. Successful login issues a 12-hour signed JWT. Protected routes decode the token and resolve its subject to a user record.

When `JWT_SECRET_KEY` is configured, it is used for signing. In local development, if it is absent, `backend/app/auth.py` creates and reuses an ignored `backend/.local_jwt_secret` file so an auto-reload does not invalidate existing tokens. Production mode fails without an explicitly configured key. The frontend stores tokens in local storage; an API 401 clears the token and returns the user to login.

Two demo users are inserted during database initialization only if their email is not already present. Their passwords must be supplied through environment variables before first initialization; startup refuses to seed a missing account if its password variable is unset. Existing account passwords are not reset on later startups. Registration and password recovery are not implemented.

## Sharing and authorization

- **Owner:** read, edit content, rename, delete, share, list collaborators, and revoke access.
- **Editor:** read and update content; cannot rename, delete, or manage collaborators.
- **Viewer:** read only.

Re-sharing an existing collaborator updates their permission instead of inserting another share. Only owners can list or modify a document's collaborators.

## File import

`POST /api/documents/upload` accepts `.txt`, `.md`, `.docx`, and `.pdf` by file extension. Each uploaded file is capped at 2 MiB. Text files must decode as UTF-8. DOCX contents are extracted with `python-docx`; expanded archive contents are capped at 20 MiB. PDF selectable text is extracted with `pypdf`. Extracted text is converted into Tiptap paragraphs and creates an owned document titled from the filename.

Imported formatting is not preserved; Markdown is literal text rather than rendered markup. Password-protected and scanned/image-only PDFs are rejected. OCR is not implemented.

## Deployment and tradeoffs

The multi-stage Dockerfile builds the frontend and copies its static output into the Python image. FastAPI serves the app and API on port 7860; the configured SQLite URL points to `/data/collabdocs.db`. `compose.yaml` requires runtime JWT and demo-password environment values and mounts a named volume at `/data`. Persistent storage must be mounted there for persistence across Hugging Face Space restarts. `.dockerignore` excludes environment files, virtual environments, node_modules, caches, local databases, and host build output. A health check calls `/api/health`, which checks API responsiveness and executes a simple database query.

SQLite and demo users suit a small evaluation MVP, not a horizontally scaled service. Production would benefit from a managed database, migrations, account lifecycle, safer cookie-based sessions with CSRF protection, operational monitoring, and real-time collaboration. Compose configuration validation and frontend production build passed, but the Docker image build and public deployment have not been verified in this environment because the Docker daemon was unavailable.
