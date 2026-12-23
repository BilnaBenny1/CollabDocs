# AI-assisted development workflow

## AI tool used

Implementation and documentation were developed with an AI assistant using Copilot SDK in VS Code. The assistant was used to help translate the supplied requirements into a working frontend, backend, tests, and deployment configuration.

## How AI assistance was used

AI assistance supported:

- Scaffolding the React and FastAPI project structure.
- Drafting SQLAlchemy models, Pydantic schemas, authentication and route implementations.
- Building the dashboard, editor, sharing dialog, and import workflow.
- Creating focused API tests and developer documentation.
- Interpreting build, test, browser, and dependency-audit feedback.

The work proceeded in stages: inspect the provided requirements and workspace; implement backend authentication, documents, and sharing; implement the frontend; add file import; then test, refine, and document the result.

## Human review and changes

Generated code was reviewed against the requirements and executed rather than accepted based on appearance alone. Test/build feedback led to fixes for request-schema validation, local JWT key persistence across backend reloads, frontend handling of stale 401 sessions, upload validation, permission checks, and delete confirmation. The upload workflow was extended to DOCX and text-based PDF after the initial TXT/Markdown implementation, with explicit limitations for scanned and encrypted PDFs.

No separate AI proposal was independently recorded as rejected. Out-of-scope capabilities such as real-time co-editing were not represented with fake functionality and are documented as incomplete.

## Verification performed

- Backend: pytest with FastAPI TestClient and a separate in-memory SQLite database. The suite covers authentication, document operations and access control, sharing, uploads, JWT secret handling, demo-user seeding requirements in development and production, and database health checks. At the latest run, all 14 tests passed.
- Frontend: `npm run build` completed successfully.
- Dependency review: `npm audit` previously reported zero vulnerabilities; the audit should be rerun after dependency changes.
- Manual integration checks: local login, dashboard/editor navigation, autosave persistence, and DOCX/PDF upload were exercised against the local app/API.
- Deployment: Dockerfile and Compose configuration were reviewed, `docker compose config --quiet` passed, and the health endpoint is covered by a backend test. A Docker image build could not run because the Docker daemon was unavailable; public Hugging Face deployment was not performed. No deployment URL is claimed.

## Limitations

There are no automated frontend/browser tests in the repository. Manual browser checks are not a substitute for an automated UI test suite. AI assistance does not replace code review, security review, or deployment validation.
