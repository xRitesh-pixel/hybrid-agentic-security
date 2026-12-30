# Project Status

## Navigation

- [Progress at a glance](#progress-at-a-glance)
- [Foundation](#foundation)
- [Implemented](#implemented)
- [Not implemented](#not-implemented)
- [Milestone acceptance](#milestone-acceptance)
- [Next implementation task](#next-implementation-task)
- [Verification evidence](#verification-evidence)
- [Documentation reconciliation](#documentation-reconciliation)

## Source of Truth

- [Official project proposal](docs/finalproposal-1.pdf)
- [Approved project roadmap](PROJECT_ROADMAP.md)

## Current Phase

First 30-day prototype - Milestones 1-3 are implemented and tested; Milestones
4-5 are implemented and covered by focused tests, but Docker verification and
calibrated end-to-end patching remain pending acceptance. Milestone 6 is in
progress.

## Progress at a glance

| Milestone | State | Evidence |
| --- | --- | --- |
| 1. Project intake | Complete | Safe ZIP validation and workspace tests |
| 2. Scanner integration | Complete | Semgrep/Bandit findings persisted or controlled errors |
| 3. AST and assessment | Complete | Bounded context and validated local Ollama decisions |
| 4. Patch and verification | Implemented; acceptance pending | Diff validation/application and restricted Docker runner implemented and unit-tested; real Docker and two-test-category verification not exercised |
| 5. Feedback integration | Implemented; acceptance pending | Deterministic feedback persistence, retry limit, environment-failure handling, and patch APIs implemented and unit-tested; calibrated success/retry demos remain pending |
| 6. Frontend and demo | In progress | Upload, analyses, findings, assessment, patch review, verification, and report UI are connected; end-to-end demo acceptance remains pending |

## Foundation

Foundation checklist:

- [x] Python 3.12 runtime
- [x] Backend virtual environment
- [x] Backend dependencies
- [x] Node.js 20 runtime
- [x] Frontend dependencies
- [x] Git runtime
- [ ] Docker Desktop daemon currently available and verified
- [x] README setup instructions
- [x] Baseline backend test
- [x] Baseline frontend build
- [x] Live backend health endpoint
- [x] Live API documentation endpoint

## Implemented

- [x] FastAPI application scaffold.
- [x] SQLite/SQLAlchemy project, analysis and finding models.
- [x] Responsive React/Vite workspace shell with a project dashboard, ZIP intake
  form, and honest empty states for analyses, findings, patch review,
  verification, and reports.
- [x] ZIP upload API with bounded storage, SHA-256 recording, archive validation,
  safe extraction, a streamed request-body limit, and cleanup when project
  registration fails.
- [x] Per-project prepared workspaces under configurable `STORAGE_ROOT`.
- [x] Project listing and upload integrated with the Projects and Dashboard pages.
- [x] Focused upload tests covering successful extraction, traversal and absolute
  path rejection, symlink rejection, and excessive compression ratios.
- [x] No seeded sample records or simulated workflow results.
- [x] Seven deduplicated, commit-pinned upstream project snapshots are organized
  under `cases/project-intake/` for intake preparation. They are not verified
  vulnerability cases or benchmark ground truth.
- [x] One version-pinned Flask feasibility case documents CVE-2023-30861 with an
  upstream advisory, vulnerable/fixed revisions, and a regression oracle. The
  oracle fails on Flask 2.2.4 and passes on Flask 2.2.5.
- [x] A static Semgrep/Bandit baseline was recorded for both pinned Flask
  revisions; neither scanner reported the CVE-specific behavior.
- [x] Semgrep and Bandit adapters run locally with normalized findings and bounded
  execution time.
- [x] Queued analyses can be run against prepared workspaces; scanner results and
  execution failures are persisted and exposed through the API.
- [x] Scanner run, persistence, failure-state, workspace-precondition, and additive
  database migration behavior have focused backend tests.
- [x] Bounded Python AST context extraction identifies enclosing class/function
  scopes and module imports for scanner locations without executing source.
- [x] Finding assessment sends bounded context only to loopback Ollama and validates
  actionable/uncertain/rejected results before persisting them.
- [x] Exact duplicate scanner records are removed before findings are stored.
- [x] Health, project, analysis, and finding APIs.
- [x] AST, context, scanner, patch, and verification interfaces.
- [x] Unified-diff validation and disposable-copy patch application.
- [x] Patch proposal, review, application, feedback, and retry-state APIs.
- [x] Restricted Docker runner with resource limits, network isolation,
  allowed-image checks, environment-failure classification, and Docker/local
  test execution interfaces.
- [x] Frontend pages for analyses, findings, patch review, verification, and
  JSON report export.

## Not Implemented

The following remains unimplemented:

- [ ] A broader curated vulnerability dataset beyond the first feasibility case.
- [ ] LangGraph orchestration.
- [ ] Real Docker verification pass and evidence of both required test categories.
- [ ] End-to-end upload → scan → assess → patch → verify acceptance demonstration.
- [ ] Research configurations A-D and required statistical evaluation.
- [ ] Authentication and multi-user operation.

## Milestone acceptance

### Milestone 1: Project intake

- [x] Supported project archives are accepted safely.
- [x] Unsafe archives are rejected.
- [x] Extraction remains within the selected workspace.
- [x] Source is prepared in a separate workspace and is
  not executed.
- [x] The upload is covered by focused tests.
- [x] The API and frontend pass baseline verification.

### Milestones 2-3: Scanner, AST, and assessment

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

### Milestone 4: Patch and verification

- [x] Unified diffs are validated and applied only to disposable copies.
- [x] Patch proposal and application APIs persist review and patch state.
- [x] A restricted Docker runner is implemented with image allowlisting,
  network isolation, resource limits, and environment-failure classification.
- [ ] A real Docker daemon run passes after applying a patch.
- [ ] Security and regression test categories both pass in a controlled
  end-to-end case.

### Milestone 5: Feedback integration

- [x] Feedback decisions and retry/attempt state are persisted.
- [x] The implementation permits at most one retry after an initial attempt.
- [x] Environment and setup failures remain incomplete and are not retry
  eligible.
- [ ] Success and retry behavior is demonstrated end-to-end with a calibrated
  local model and controlled fixture.

## Next Implementation Task

**Milestone 6: Frontend and final demo.**

- [x] Persist patch and feedback state.
- [x] Add proposal, application, and feedback API routes.
- [x] Enforce one-retry eligibility and environment-failure handling.
- [ ] Exercise an end-to-end upload → scan → assess → patch → verify demo.
- [x] Add report and verification states to the frontend.
- [ ] Exercise the API patch and verification flow with the calibrated local model.
- [ ] Repeat success and retry demos with controlled fixtures.

Per the [approved roadmap](PROJECT_ROADMAP.md), do not send project source to a hosted
model without explicit approval.

## Verification evidence

| Check | Result |
| --- | --- |
| Backend suite | 64 passed; one `PytestCollectionWarning` and one existing Starlette/httpx deprecation warning |
| Frontend production build | Passed |
| Upload UI/API smoke test | Click accepted; Requests symlink archive rejected visibly |
| Flask CVE-2023-30861 regression oracle | Fails on 2.2.4; passes on 2.2.5 |
| Pinned-source scanner baseline | Semgrep: 0; Bandit: 9 on each revision; neither caught the CVE behavior |
| Scanner service smoke test | Both ran; Bandit B101 normalized from temporary Python source |
| AST context | Scope/import extraction, path confinement, invalid inputs, and bounds tested |
| Ollama assessment | Local 0.40.26; Qwen2.5-Coder 1.5B; real API result validated and persisted |
| Controlled assessment calibration | Qwen2.5-Coder 1.5B returned `uncertain` for both controls. Qwen2.5-Coder 7B classified interpolated SQL as `actionable` and a bound-parameter safe control as `rejected`; synthetic controls only, API/patch verification not yet exercised |
| Temporary API health/OpenAPI checks | Passed; temporary database/storage removed |
| Frontend and demo controls | Production build passed; findings assessment, patch review, verification, and JSON report export connected |
| Windows scanner smoke | Semgrep/Bandit scan completed for the demo Flask archive after fixing Bandit progress-prefix JSON parsing; 1,083 findings persisted |
| Patch and verification unit coverage | Focused patch-agent, patch-applier, test-runner, Docker-runner, and milestone-5 feedback tests passed |
| Docker runtime check | Docker CLI 29.10.2 is installed, but the Linux daemon was unavailable; no real container verification passed |

Start the backend before evaluating current API endpoints. The frontend now
launches analyses and displays findings and assessment results, but patch and
verification acceptance still require a running Docker daemon and a calibrated
end-to-end fixture.

The 1.5B local model has not demonstrated reliable separation of actionable and
safely mitigated findings. The 7B model passed two synthetic triage controls,
but the API patch and verification flow remains unvalidated. Do not treat this
limited control pair as end-to-end milestone acceptance.

## Documentation reconciliation

- The proposal remains the approved scope and still requires LangGraph,
  Pydantic validation, Docker verification, retry feedback, approximately
  10-20 evaluation cases, configurations A-D, and the required metrics.
- `PROJECT_ROADMAP.md` correctly describes patch and Docker work as implemented
  in its feature table but previously marked the 30-day patch milestones as
  complete. They are now described here as implemented and unit-tested only;
  Docker execution and end-to-end acceptance remain pending.
- The approved roadmap's Month 2-10 work is not complete evidence. Only the
  first feasibility case and prototype components are documented.
- The frontend now has connected analyses and findings workflows in addition to
  upload, patch review, verification, and report surfaces. This reconciles the
  code with the earlier status note that findings and assessment were not
  connected.
- Docker Desktop is not treated as verified in this status document because the
  CLI is installed but the daemon was unavailable during the live check.
