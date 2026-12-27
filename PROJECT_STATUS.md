# Project Status

## Source of Truth

- [Official project proposal](docs/finalproposal-1.pdf)
- [Approved project roadmap](PROJECT_ROADMAP.md)

## Current Phase

First 30-day prototype - Milestone 1: project upload and safe project preparation.

## Foundation Completion

Foundation setup checklist is complete.

- [x] Python 3.12 runtime
- [x] Backend virtual environment
- [x] Backend dependencies
- [x] Node.js 20 runtime
- [x] Frontend dependencies
- [x] Git runtime
- [x] Docker Desktop available
- [x] README setup instructions
- [x] Baseline backend test
- [x] Baseline frontend build
- [x] Live backend health endpoint
- [x] Live API documentation endpoint

## Implemented

- FastAPI application scaffold.
- SQLite/SQLAlchemy project, analysis and finding models.
- Responsive React/Vite workspace shell with dashboard, project drafts, and
  empty states for analyses, findings, patch review, verification, and reports.
- The frontend has no seeded sample records or simulated workflow results. Its
  project form saves only an in-memory draft and does not call the backend.
- Seven deduplicated, commit-pinned upstream project snapshots are organized
  under `cases/project-intake/` for intake preparation. They are not verified
  vulnerability cases or benchmark ground truth.
- Health endpoint.
- Project and analysis APIs.
- AST, context, scanner, patch and verification interfaces.

## Not Implemented

The following remains outside the current foundation task:

- ZIP upload and archive extraction.
- Disposable project-copy preparation.
- Curated vulnerability cases with vulnerable/fixed commits and verified test
  expectations.
- Frontend/backend integration for project intake and analysis execution.
- Semgrep and Bandit execution.
- AST-context workflow integration.
- Assessment, patch and feedback agents.
- LangGraph orchestration.
- Unified diff application.
- Docker security and regression verification.
- Authenticated or multi-user operation.

## First-Milestone Definition of Done

Milestone 1 is complete only after:

- A supported project archive is accepted safely.
- Unsafe archives are rejected.
- Extraction remains within the selected workspace.
- A disposable project copy is created.
- The original project remains unchanged.
- The upload is covered by focused tests.
- The API and frontend can still pass baseline verification.

## Next Implementation Task

Implement and test the safe ZIP upload and project-copy preparation workflow.
Do not begin scanner integration or later milestones until this foundation and
the next milestone task are approved.

## Current Verification Results

- Backend tests: 2 passed.
- Frontend production build: passed after removal of seeded frontend fixtures.
- Live health endpoint: `{"status":"ok"}`.
- Live API documentation: HTTP 200.
- Docker Desktop: available and verified.
