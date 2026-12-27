# Project Status

## Source of Truth

- [Official project proposal](docs/finalproposal-1.pdf)
- [Approved project roadmap](PROJECT_ROADMAP.md)

## Current Phase

First 30-day prototype - Milestone 1 complete: project upload and safe project
preparation. The analysis workflow has not started.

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
- Responsive React/Vite workspace shell with a project dashboard, ZIP intake
  form, and honest empty states for analyses, findings, patch review,
  verification, and reports.
- ZIP upload API with bounded storage, SHA-256 recording, archive validation,
  safe extraction, a streamed request-body limit, and cleanup when project
  registration fails.
- Per-project prepared workspaces under configurable `STORAGE_ROOT`.
- Project listing and upload integrated with the Projects and Dashboard pages.
- Focused upload tests covering successful extraction, traversal and absolute
  path rejection, symlink rejection, and excessive compression ratios.
- No seeded sample records or simulated workflow results.
- Seven deduplicated, commit-pinned upstream project snapshots are organized
  under `cases/project-intake/` for intake preparation. They are not verified
  vulnerability cases or benchmark ground truth.
- One version-pinned Flask feasibility case documents CVE-2023-30861 with an
  upstream advisory, vulnerable/fixed revisions, and a regression oracle. The
  oracle fails on Flask 2.2.4 and passes on Flask 2.2.5.
- A static Semgrep/Bandit baseline was recorded for both pinned Flask
  revisions; neither scanner reported the CVE-specific behavior.
- Health endpoint.
- Project and analysis APIs.
- AST, context, scanner, patch and verification interfaces.

## Not Implemented

The following remains outside project intake:

- A broader curated vulnerability dataset beyond the first feasibility case.
- Semgrep and Bandit execution.
- AST-context workflow integration.
- Assessment, patch and feedback agents.
- LangGraph orchestration.
- Unified diff application.
- Docker security and regression verification.
- Authenticated or multi-user operation.

## First-Milestone Definition of Done

Milestone 1 acceptance checks:

- [x] A supported project archive is accepted safely.
- [x] Unsafe archives are rejected.
- [x] Extraction remains within the selected workspace.
- [x] The uploaded source is prepared in a separate project workspace and is
  not executed.
- [x] The upload is covered by focused tests.
- [x] The API and frontend pass baseline verification.

## Next Implementation Task

Not started. The proposed next task is to integrate Semgrep and Bandit as
backend scanner adapters with normalized findings, then validate them on the
verified feasibility case. Keep scanner and AI execution separate from
archive preparation, and do not execute untrusted repository code outside an
explicitly designed verification boundary.

## Current Verification Results

- Backend tests: 10 passed.
- Frontend production build: passed.
- Browser-to-API smoke test: pinned Click archive accepted and displayed as
  prepared; pinned Requests archive rejected with a visible symlink error.
- Flask CVE-2023-30861 case: the same session-refresh regression test fails on
  the pinned vulnerable version and passes on the pinned fixed version.
- Static baseline: Semgrep 1.190.0 reported 0 findings; Bandit 1.9.4 reported
  the same 9 findings on both revisions, with none in the affected file.
- Temporary API health and OpenAPI checks passed. The verification backend and
  its temporary database/storage were stopped and removed after testing.
- The frontend dev server may still be open, but the backend is not currently
  running; start the backend before evaluating uploads.
- Test run reports one upstream Starlette/httpx deprecation warning.
