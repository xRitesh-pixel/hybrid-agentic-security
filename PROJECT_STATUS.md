# Project Status

## Source of Truth

- [Official project proposal](docs/finalproposal-1.pdf)
- [Approved project roadmap](PROJECT_ROADMAP.md)

## Current Phase

First 30-day prototype - Milestones 1-3 complete: safe project preparation,
persisted Semgrep/Bandit results, bounded AST context, and local structured
assessment.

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
- Semgrep and Bandit adapters run locally with normalized findings and bounded
  execution time.
- Queued analyses can be run against prepared workspaces; scanner results and
  execution failures are persisted and exposed through the API.
- Scanner run, persistence, failure-state, workspace-precondition, and additive
  database migration behavior have focused backend tests.
- Bounded Python AST context extraction identifies enclosing class/function
  scopes and module imports for scanner locations without executing source.
- Finding assessment sends bounded context only to loopback Ollama and validates
  actionable/uncertain/rejected results before persisting them.
- Exact duplicate scanner records are removed before findings are stored.
- Health endpoint.
- Project and analysis APIs.
- AST, context, scanner, patch and verification interfaces.

## Not Implemented

The following remains outside project intake:

- A broader curated vulnerability dataset beyond the first feasibility case.
- Analysis and findings frontend workflow.
- Patch and feedback agents.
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

## Scanner and AST/Assessment Definition of Done

- [x] Semgrep and Bandit run on prepared workspaces and return normalized,
  persisted findings or controlled errors.
- [x] Exact duplicate scanner records are removed.
- [x] AST context reads are bounded and confined to the prepared workspace.
- [x] Assessment output is validated against actionable/uncertain/rejected
  states before it is persisted.
- [x] Assessment uses a loopback-only Ollama endpoint and does not execute
  project code or send source context to a hosted model.
- [x] Focused tests cover scanner persistence, AST context, invalid assessment
  output, failure behavior, and additive database migrations.

## Next Implementation Task

Connect the scanner and assessment APIs to the frontend so users can launch
analyses and review finding context and triage output. Do not send project
source to a hosted model without explicit approval.

## Current Verification Results

- Backend tests: 33 passed; one existing Starlette/httpx deprecation warning.
- Frontend production build: passed.
- Browser-to-API smoke test: pinned Click archive accepted and displayed as
  prepared; pinned Requests archive rejected with a visible symlink error.
- Flask CVE-2023-30861 case: the same session-refresh regression test fails on
  the pinned vulnerable version and passes on the pinned fixed version.
- Static baseline: Semgrep 1.190.0 reported 0 findings; Bandit 1.9.4 reported
  the same 9 findings on both revisions, with none in the affected file.
- Composed scanner smoke test: both tools ran against a temporary Python
  workspace, and Bandit B101 was normalized as expected.
- AST-context tests cover enclosing scopes/imports, workspace path confinement,
  invalid source/locations, and excerpt size limits.
- Local Ollama 0.40.26 signature verified; `qwen2.5-coder:1.5b` installed
  (986 MB). A real local model response passed schema validation through the
  API, and its assessment fields persisted to a temporary database.
- Temporary API health and OpenAPI checks passed. The verification backend and
  its temporary database/storage were stopped and removed after testing.
- The frontend dev server may still be open, but the backend is not currently
  running; start the backend before evaluating uploads.
- Test run reports one upstream Starlette/httpx deprecation warning.
