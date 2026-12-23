# CollabDocs — Ajaia LLC take-home submission

## Project overview

CollabDocs is a lightweight collaborative document workspace. Users can create and edit rich-text documents, import supported files, and share documents with existing users as editors or viewers.

## Implemented features

- JWT login and current-user lookup for two database-seeded demo accounts.
- Owned and shared document lists, title search, document create/read/update, owner-only rename and deletion.
- Tiptap rich-text editing with bold, italic, underline, headings, and ordered and bulleted lists.
- Debounced JSON autosave (about 800 ms) with saving, saved, and failure status.
- Owner-controlled sharing, collaborator listing, permission changes, and access revocation.
- TXT, Markdown, DOCX, and PDF import, limited to 2 MiB per uploaded file. Imported content is editable; original formatting is not retained.
- Responsive React dashboard and editor.

## Technology stack

- Frontend: React 18, Vite, Tailwind CSS, React Router, Tiptap, Axios.
- Backend: Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic, PyJWT, Argon2.
- Tests: pytest and FastAPI TestClient with an isolated in-memory SQLite database.
- Deployment configuration: multi-stage Dockerfile, Compose configuration for local use, and Hugging Face Docker Space metadata.

## Local setup (Windows PowerShell)

From the project root:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
notepad backend\.env
```

In the private `backend\.env`, set `JWT_SECRET_KEY`, `BILNA_DEMO_PASSWORD`, and `ANJALI_DEMO_PASSWORD`. Do not upload or commit this file. Demo passwords are required before the accounts are first created; changing these values later does not reset existing accounts.

Start the backend in one terminal:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --env-file .env
```

Start the frontend in a second terminal from the project root:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. More detailed installation, API, upload, and Docker instructions are in `README.md`.

## Demo accounts

- Bilna — `bilna@example.com`
- Anjali — `anjali@example.com`

The passwords are environment-configured credentials and are intentionally not included in this submission. Provide them privately to the assessor only if requested; do not put them in Google Drive or public source control.

## Automated verification

- Backend: **14 tests passed** in the latest run. Tests cover authentication, document operations, access control, sharing, file imports, database health, and required demo-password configuration.
- Frontend: the production build completed successfully with `npm run build`.
- Automated frontend/browser tests are not included.
- The Docker Compose configuration was validated previously. The Docker image itself has not been successfully built or run because the Docker daemon was unavailable.

## Deployment and walkthrough

No hosted deployment has been completed, so no live deployment URL is claimed. The Dockerfile targets Hugging Face Spaces on port 7860; hosted SQLite persistence requires a read-write volume mounted at `/data`.

`Walkthrough-Video-Link.txt` is a placeholder until a real walkthrough is recorded and uploaded. No screenshot files are currently present in the project; capture actual application screenshots before submission.

## Known limitations

- No registration, password recovery, account management, real-time co-editing, conflict resolution, version history, comments, or document export.
- Markdown markup and DOCX/PDF styling are not converted to rich formatting. Scanned and password-protected PDFs are unsupported; OCR is not implemented.
- SQLite is suitable for a small demo, not concurrent or horizontally scaled production use. Persistent storage is required on a hosted Space, and database migrations are not included.
- JWTs are stored in browser local storage; stronger production session handling is advisable.
- Opening a document as a Viewer can currently trigger an unnecessary autosave attempt during editor initialization. The API correctly rejects it, but the UI may show a save-failed status; this needs a frontend fix and regression test.

## Future improvements

- Prevent editor initialization from triggering autosave and add automated browser tests.
- Add account registration, password reset, secure session handling, and rate limiting.
- Replace SQLite with a managed database for production; add migrations, backup, and concurrency validation.
- Add real-time collaboration, conflict resolution, version history, comments, and export.
- Complete and verify a Docker image build and hosted deployment.
