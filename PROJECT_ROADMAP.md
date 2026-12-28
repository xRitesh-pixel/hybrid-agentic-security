# Hybrid Agentic Security Project Roadmap

> **Scope note:** This roadmap preserves the approved objectives and timeline.
> Live implementation evidence is tracked in
> [PROJECT_STATUS.md](PROJECT_STATUS.md).

## Navigation

- [Project understanding and current status](#1-project-understanding-and-current-status)
- [Final project objective](#2-final-project-objective)
- [First 30-day prototype](#3-first-30-day-prototype-roadmap)
- [Long-term completion roadmap](#4-long-term-completion-roadmap)
- [Team responsibilities](#5-suggested-team-responsibilities)
- [GitHub workflow](#6-github-workflow)
- [Milestone completion criteria](#7-milestone-completion-criteria)
- [Risks and mitigations](#8-major-risks-and-mitigation)
- [Final completion definition](#9-final-definition-of-project-completion)

## 1. Project Understanding and Current Status

### Proposal source

The official proposal is preserved in [finalproposal-1.pdf](docs/finalproposal-1.pdf).

The proposal is the primary source of truth for project scope, methodology, implementation, and evaluation.

### Proposal requirements

| Area | Approved requirement |
| --- | --- |
| Detection | Python focus; Semgrep, Bandit, AST context, and three bounded LLM roles |
| Orchestration | LangGraph deterministic workflow |
| Structured data | Pydantic validation for inputs and outputs |
| Patch format | Minimal unified diffs |
| Patch isolation | Apply only to disposable, version-pinned project copies |
| Verification | Restricted Docker; targeted security and available regression tests |
| Attempts | One initial patch plus at most one retry for a diagnosable code failure |
| Environment failures | Mark verification incomplete, never patch success/failure |
| Dataset | Five-case feasibility pilot; then approximately 10-20 authentic cases if available |
| Evaluations | A: static-only; B: LLM-only; C: scanner-assisted single-pass; D: hybrid |
| Metrics | Precision, recall, F1, patch validity, security/regression pass rates, verified repair rates, time, and resources |

| Proposal topic | Section | Pages |
| --- | --- | ---: |
| Objectives | 1.3 | 2 |
| Features and requirements | 1.4, 1.7 | 2-5 |
| Architecture | 4.1.1 | 17-24 |
| Algorithm and retry policy | 4.1.1.3 | 21-23 |
| Data preparation | 4.1.3 | 28 |
| Patch states | 4.1.4 | 28-29 |
| Implementation and testing | 4.1.5-4.1.6 | 29-30 |
| Experimental design | 4.2 | 30-33 |
| Expected output | Chapter 5 | 34 |

### Implementation snapshot

| Area | Current state |
| --- | --- |
| Project intake | Safe ZIP upload and prepared workspaces implemented |
| Scanners | Semgrep/Bandit adapters and persisted normalized findings implemented |
| AST and assessment | Bounded Python context and loopback-only Ollama assessment implemented |
| Patch and verification | Not implemented |
| Orchestration | LangGraph not implemented |
| Frontend | Intake connected; scan/assessment results not connected |
| Cases | One verified feasibility case; broader pilot/final dataset pending |

The complete upload-to-verification workflow cannot yet run. See
[current project status](PROJECT_STATUS.md) for test results and the next
implementation task.

### Assumptions

- The first 30-day deadline is an implementation milestone and not a complete research-evaluation period.
- The final Gantt chart in Appendix A is indicative; its exact month-by-month details require supervisor approval.
- Local Ollama with `qwen2.5-coder:1.5b` is selected for the current prototype;
  final experiment-model selection remains subject to evaluation.
- Docker Desktop availability and container execution permissions on student machines require confirmation.
- The target dataset is approximately 10-20 cases only after the feasibility pilot.

## 2. Final Project Objective

Deliver and empirically evaluate a Python vulnerability-repair platform that:

| # | Objective |
| ---: | --- |
| 1 | Accept Python repositories or prepared version-pinned cases |
| 2 | Run Semgrep/Bandit and normalize their evidence |
| 3 | Extract bounded AST-derived context |
| 4 | Classify findings as actionable, uncertain, or rejected |
| 5 | Generate minimal unified-diff patches for actionable findings |
| 6 | Apply patches only to disposable copies |
| 7 | Run targeted security and regression tests in restricted Docker |
| 8 | Use structured feedback for at most one eligible patch revision |
| 9 | Retain traceable findings, patches, commands, logs, and verification states |
| 10 | Compare configurations A-D using the required metrics |
| 11 | Report evidence under selected conditions, not proof of universal security |

## 3. First 30-Day Prototype Roadmap

The prototype should demonstrate the complete workflow using a small, controlled vulnerable fixture. It does not need a complete research dataset or a polished analytics interface.

### Critical prototype path

```mermaid
flowchart LR
    I[Project intake] --> W[Safe workspace]
    W --> S[Scanners]
    S --> A[AST context and assessment]
    A --> P[Patch proposal]
    P --> D[Disposable application]
    D --> V[Docker verification]
    V --> F[Eligible feedback retry]
    F --> UI[Frontend result]
```

| Milestone | Schedule | Work, deliverable, and exit gate | State |
|---|---:|---|---|
| Upload and project preparation | Days 1-7 | Validate/extract ZIPs into unique workspaces; deliver upload API; reject unsafe archives and safely prepare valid projects | Complete |
| Scanner integration | Days 8-12 | Add Semgrep/Bandit adapters and normalized evidence; store results; both tools return findings or controlled errors | Complete |
| AST context and assessment | Days 13-17 | Add bounded AST, deduplication, assessment and Pydantic output; supply relevant context and reject invalid output | Complete |
| Patch and Docker verification | Days 18-23 | Validate diffs, apply to disposable copies, run Docker security/regression tests; valid patch passes and environment failures are incomplete | **Complete** |
| Feedback and prototype integration | Days 24-27 | Add deterministic feedback, persistence, two-attempt limit; only eligible code failures retry once | **Complete** |
| Frontend and final demo | Days 28-30 | Display upload, evidence, patch diff, retry and test results; repeat success/retry demos | In Progress |

### Essential prototype features

| Feature | State |
| --- | --- |
| Project upload and archive validation | [x] Complete |
| Semgrep and Bandit | [x] Complete |
| AST context and structured assessment | [x] Complete |
| Unified diff validation | [x] Implemented |
| Disposable-copy patch application | [x] Implemented |
| Docker security and regression tests | [ ] Planned |
| One eligible feedback-guided retry | [x] Implemented |
| Traceable findings and final states | [ ] In progress |
| Basic result display | [ ] Planned |

### Features to defer

- [ ] Complete 10-20-case dataset.
- [ ] Statistical experiment reporting.
- [ ] Authentication and multi-user management.
- [ ] Distributed jobs or queues.
- [ ] Advanced repository indexing.
- [ ] Complete code-property graph analysis.
- [ ] Advanced dashboards and report exports.
- [ ] External CI integration.
- [ ] Production-scale container orchestration.

## 4. Long-Term Completion Roadmap

The proposal describes an approximately ten-month overall schedule. Month 1
covers the prototype; Months 2-10 extend it through evaluation and final
delivery. The first 30 days are broken into smaller milestones above.

| Period | Focus and deliverable | Exit criterion | State |
|---|---|---|---|
| Month 1 | Stabilize prototype, integrate, test; baseline/setup/API docs | Core demo repeats; major failures controlled | In progress |
| Month 2 | Five-case feasibility pilot; license/reference-fix review | Vulnerable behavior reproduces in controlled environments | Planned |
| Month 3 | Dataset plan and version-pinned case manager; 10-20 candidates if available | Each case has commits, evidence, tests, commands, setup notes | Planned |
| Month 4 | Refine scanners, context, normalization; benchmark inputs | Context and findings reproduce on recorded cases | Planned |
| Month 5 | Refine agents/orchestration; prompts, schemas, retry state | Outputs validate; retry eligibility is centrally enforced | Planned |
| Month 6 | Harden patching/Docker; restricted runner, limits, logs, rollback | Host files/network protected; partial patches removed | Planned |
| Month 7 | Implement A-D configurations and experiment scripts | Same cases/procedures across applicable configurations | Planned |
| Month 8 | Repeat experiments and collect data | All required metrics are calculable | Planned |
| Month 9 | Analyze results and rerun affected experiments | Claims correspond to raw evidence | Planned |
| Month 10 | Final testing, docs, report, slides, demonstration | Demo passes without manual code repair | Planned |

### Required case metadata

| Record for each case | Required contents |
| --- | --- |
| Source identity | Repository URL, license, vulnerable and fixed commits |
| Vulnerability | CVE/CWE where available; affected source location |
| Evidence | Scanner findings and targeted security test/original proof |
| Reproducibility | Regression suite, environment requirements, setup/test commands |

> **Do not supply the fixed commit or reference patch to a patch-generating LLM.**

### Required metrics

| Metric | Measurement |
| --- | --- |
| Detection precision, recall, F1 | Finding-level or case-level, with explicit denominator |
| Patch validity | Valid generated unified diffs |
| Security-test pass rate | Targeted vulnerability tests passed |
| Regression-test pass rate | Applicable regression suites passed |
| Verified repair rate | Attempt-level and finding-level |
| Resource use | Execution time, model/API usage, CPU, memory, container |
| Incomplete verification | Count of attempts blocked by environment/setup failures |

No metric should silently exclude failed applications or invalid environments except from the explicitly completed-test denominator.

## 5. Suggested Team Responsibilities

| Team area | Responsibilities |
| --- | --- |
| Backend and verification | Case manager; intake/validation; scanners; AST/context; patch manager; Docker verification; SQLite trace storage; tests |
| AI agents and orchestration | LangGraph; Assessment/Patch/Feedback agents; Pydantic schemas; prompts/model config; retry and failure classification; agent tests |
| Frontend and research | React dashboard; upload/selection; findings/patch/verification views; report export; case docs; experiment config/results; final report/demo |

### Required collaboration

| Teams | Agree on |
| --- | --- |
| Backend + AI | Finding, context, and patch-result schemas |
| Backend + frontend | API and verification response models |
| AI + frontend | Retry and patch-review states |
| All teams | Case selection, experiment protocol, integration tests, final report |

## 6. GitHub Workflow

### Branch conventions

| Branch | Purpose |
| --- | --- |
| `main` | Approved demonstration and final release |
| `develop` | Integrated, tested work |
| `feature/<name>` | Feature implementation |
| `fix/<name>` | Defect correction |
| `experiment/<name>` | Dataset or evaluation scripts |

### Milestones

| # | GitHub milestone |
| ---: | --- |
| 1 | 30-day prototype |
| 2 | Feasibility pilot |
| 3 | Final dataset |
| 4 | Agent refinement |
| 5 | Verification hardening |
| 6 | Baseline experiments |
| 7 | Hybrid evaluation |
| 8 | Final report and demonstration |

### Issues

Each issue should include:

- [ ] Proposal requirement or proposal-derived objective.
- [ ] Expected output and dependencies.
- [ ] Test plan.
- [ ] Owner and milestone.

### Pull requests

Each pull request should:

- [ ] Target `develop`.
- [ ] Include focused tests.
- [ ] Update directly related documentation.
- [ ] Receive at least one teammate approval.
- [ ] Include UI screenshots for frontend changes.

Conduct a short weekly progress review and update issue states beforehand.

## 7. Milestone Completion Criteria

A milestone is complete only when all applicable checks pass:

- [ ] Code is integrated into `develop`.
- [ ] Focused tests pass and important failures are tested.
- [ ] An end-to-end demonstration succeeds.
- [ ] Proposal reference and related documentation are recorded.
- [ ] Raw outputs/logs are retained where applicable.
- [ ] At least one teammate reviews the change.

A finding is not complete merely because a scanner or LLM produces text. It requires stored evidence, a validated state, and reproducible output.

## 8. Major Risks and Mitigation

| Risk | Mitigation |
|---|---|
| No usable LLM access | Support replaceable model interfaces; cache fixtures; use a local open-weight model where feasible |
| LLM cost or rate limits | Limit prototype requests; use small contexts; store responses; enforce attempt counts |
| Incorrect or insecure patches | Apply only validated diffs to disposable copies; verify independently |
| Docker unavailable or unsafe | Use pinned images, resource limits and disabled networking; classify setup failures clearly |
| Scanner false positives | Assessment Agent; confidence as descriptive only; adjudicated ground truth |
| Authentic cases unavailable | Complete the five-case pilot first; report excluded cases and final selected size transparently |
| Environment-dependent tests | Retain setup commands and versions; never convert environment failures into patch success or failure |
| Source licensing issues | Record license and usage terms before adding a repository case |
| Integration defects | Freeze core schemas early; use incremental integration and weekly demos |
| Dataset or metric inconsistency | Predefine ground truth and denominators before experiments |
| Schedule pressure | Remove report polish and advanced features before reducing core workflow or dataset integrity |
| Attempt-limit ambiguity | Centralize retry control; maximum of two attempts; environment failures do not trigger retries |

## 9. Final Definition of Project Completion

The project is complete when:

- [ ] The working prototype performs the proposal-defined workflow.
- [ ] Project intake and Docker isolation are demonstrably safe.
- [x] Patches use validated unified diffs.
- [ ] Patches are verified only after both required test categories pass.
- [ ] Feedback causes at most one eligible revision.
- [ ] All states and attempt outcomes are retained.
- [ ] Approximately 10-20 authentic cases are evaluated if available.
- [ ] Configurations A-D are compared under consistent conditions.
- [ ] All required metrics use explicit denominators.
- [ ] Repeated runs and resource use are documented.
- [ ] Limitations are stated accurately.
- [ ] The frontend displays findings, patches, and verification evidence.
- [ ] The final report and presentation reproduce the repository and experiment data.
- [ ] No proposed result is presented as implemented or achieved before evidence exists.
