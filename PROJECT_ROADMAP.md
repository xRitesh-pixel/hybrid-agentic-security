# Hybrid Agentic Security Project Roadmap

## 1. Project Understanding and Current Status

### Proposal source

The official proposal is preserved in [finalproposal-1.pdf](docs/finalproposal-1.pdf).

The proposal is the primary source of truth for project scope, methodology, implementation, and evaluation.

### Proposal requirements

- A Python-focused framework combining Semgrep, Bandit, AST context extraction, and three bounded LLM roles.
- LangGraph as the deterministic agent workflow orchestrator.
- Pydantic structured input and output validation.
- Candidate patches represented as minimal unified diffs.
- Patch application only to a disposable, version-pinned project copy.
- Independent Docker verification using targeted security tests and available regression tests.
- Maximum of two patch-generation attempts per finding:
  - one initial attempt;
  - one retry only for a diagnosable code-related failure.
- Environment failures must be verification incomplete, not patch failures or successes.
- Five-case feasibility pilot followed by approximately 10-20 reproducible authentic cases, subject to availability.
- Four evaluation configurations:
  - A. Static-analysis-only.
  - B. LLM-only.
  - C. Scanner-assisted single-pass LLM.
  - D. Proposed hybrid framework.
- Required metrics: precision, recall, F1-score, patch validity, security-test pass rate, regression-test pass rate, attempt-level and finding-level verified repair rates, execution time, and resource consumption.

Relevant proposal sections:

- Objectives: Section 1.3, page 2.
- Features and requirements: Sections 1.4 and 1.7, pages 2-5.
- Architecture: Section 4.1.1, pages 17-24.
- Algorithm and retry policy: Section 4.1.1.3, pages 21-23.
- Data preparation: Section 4.1.3, page 28.
- Patch states: Section 4.1.4, pages 28-29.
- Implementation and testing: Sections 4.1.5-4.1.6, pages 29-30.
- Experimental design: Section 4.2, pages 30-33.
- Expected output: Chapter 5, page 34.

### Existing implementation

Verified by repository inspection:

- FastAPI project, analysis, and finding APIs exist.
- SQLite/SQLAlchemy models exist.
- React/Vite starter interface exists.
- Basic project, AST, context, scanner, patch, feedback, and verification modules exist as scaffolds or helpers.
- Semgrep and Bandit execution is not implemented.
- Patch application and Docker verification are not implemented.
- LangGraph orchestration is not implemented.
- The complete upload-to-verification workflow cannot currently run.
- No vulnerability case dataset or final experiment dataset exists.

### Assumptions

- The first 30-day deadline is an implementation milestone and not a complete research-evaluation period.
- The final Gantt chart in Appendix A is indicative; its exact month-by-month details require supervisor approval.
- The hosted model or open-weight model has not been selected.
- Docker Desktop availability and container execution permissions on student machines require confirmation.
- The target dataset is approximately 10-20 cases only after the feasibility pilot.

## 2. Final Project Objective

Deliver and empirically evaluate a Python vulnerability-repair platform that:

1. Accepts Python repositories or prepared version-pinned cases.
2. Runs Semgrep and Bandit and normalizes their evidence.
3. Extracts bounded AST-derived context.
4. Uses an assessment agent to classify findings as actionable, uncertain, or rejected.
5. Generates minimal unified-diff patches for actionable findings.
6. Applies patches only to disposable copies.
7. Runs targeted security tests and available regression tests in a restricted Docker environment.
8. Uses structured feedback for at most one eligible patch revision.
9. Produces traceable findings, patches, commands, logs, and verification states.
10. Compares configurations A-D using the proposal's evaluation metrics.
11. Reports findings as evidence under selected test conditions, not as proof of universal security.

## 3. First 30-Day Prototype Roadmap

The prototype should demonstrate the complete workflow using a small, controlled vulnerable fixture. It does not need a complete research dataset or a polished analytics interface.

### Critical prototype path

`Project intake -> safe disposable copy -> scanners -> AST context -> assessment -> patch -> disposable application -> Docker verification -> eligible feedback retry -> frontend result`

| Milestone | Duration | Major tasks | Deliverables | Completion test |
|---|---:|---|---|---|
| Upload and project preparation | Days 1-7 | ZIP validation, secure extraction, unique workspace creation, prepared-case support | Upload API and isolated project copy | Unsafe ZIP entries are rejected; valid project is extracted safely |
| Scanner integration | Days 8-12 | Semgrep and Bandit adapters, normalized findings, source locations and evidence | Stored scanner findings | Both scanners run on a fixture and produce normalized results or controlled errors |
| AST context and assessment | Days 13-17 | AST parsing, bounded context, deduplication, Assessment Agent, Pydantic output | Actionable/uncertain/rejected finding states | Actionable findings receive relevant context; invalid agent output is rejected |
| Patch and Docker verification | Days 18-23 | Unified diff validation, disposable-copy application, Docker runner, security and pytest execution | Applied patch and verification state | Valid patch passes applicable security/regression tests; invalid environment is incomplete |
| Feedback and prototype integration | Days 24-27 | Feedback Agent, two-attempt limit, deterministic workflow, state persistence | Complete workflow and one eligible retry | Eligible code failure receives one retry; infrastructure failure does not |
| Frontend and final demo | Days 28-30 | Upload, finding evidence, patch diff, retry status, test results | Demonstrable dashboard and demo script | Repeatable end-to-end run on success and retry fixtures |

### Essential prototype features

- Project upload or prepared fixture selection.
- Repository and archive validation.
- Semgrep and Bandit.
- AST context extraction.
- Structured finding assessment.
- Unified diff validation.
- Disposable-copy patch application.
- Docker-based security and regression testing.
- One eligible feedback-guided retry.
- Traceable findings and final states.
- Basic result display.

### Features to defer

- Complete 10-20-case dataset.
- Statistical experiment reporting.
- Authentication and multi-user management.
- Distributed jobs or queues.
- Advanced repository indexing.
- Complete code-property graph analysis.
- Advanced dashboards and report exports.
- External CI integration.
- Production-scale container orchestration.

## 4. Following 8-9-Month Completion Roadmap

The proposal describes an approximately ten-month overall schedule. The first 30 days are an implementation prototype; the remaining blocks complete the system and empirical evaluation.

| Period | Major tasks | Deliverables | Completion criteria |
|---|---|---|---|
| Month 1 | Stabilize prototype, improve integration, add unit and workflow tests | Working baseline, setup guide, API documentation | Core demo passes repeatedly; major failures are controlled |
| Month 2 | Complete five-case feasibility pilot, verify licenses and reference fixes | Pilot report and case eligibility records | Vulnerable source and expected behavior can be reproduced in controlled environments |
| Month 3 | Finalize the case dataset plan and version-pinned case manager | Approximately 10-20 finalized candidate cases if available | Every case has commits, evidence, security test, regression command and setup notes |
| Month 4 | Refine scanners, context extraction and finding normalization | Improved detection module and benchmark inputs | Context and findings are reproducible on recorded cases |
| Month 5 | Refine all three agents and deterministic orchestration | Versioned prompts, schemas and retry state handling | Agent outputs are validated; retry eligibility is enforced centrally |
| Month 6 | Harden patch application and Docker verification | Restricted runner, limits, test logs and rollback | Host files and network are protected; partial patches are removed |
| Month 7 | Implement configurations A-D consistently | Reproducible baseline and hybrid experiment scripts | Applicable configurations use the same cases and test procedures |
| Month 8 | Execute repeated experiments and collect raw data | Raw counts, logs, timing and model usage | All required metrics are calculable |
| Month 9 | Analyze results, improve weak areas, rerun affected experiments | Final quantitative comparison and limitation analysis | Final claims correspond to raw evidence |
| Month 10 | Final testing, documentation, report and presentation | Final release, report, slides and demonstration | Final demonstration passes without manual code repair |

### Required case metadata

For each vulnerability case, retain:

- repository URL;
- license;
- vulnerable commit;
- fixed commit;
- CVE/CWE identifier where available;
- scanner findings;
- affected source location;
- targeted security test or original proof;
- available regression suite;
- environment requirements;
- setup and test commands.

The fixed commit and reference patch must not be supplied to any patch-generating LLM.

### Required metrics

- detection precision;
- detection recall;
- finding-level or case-level F1-score;
- patch validity rate;
- security-test pass rate;
- regression-test pass rate;
- attempt-level verified repair rate;
- finding-level verified repair rate;
- execution time;
- model/API usage;
- CPU, memory and container resource consumption;
- number of incomplete verification attempts.

No metric should silently exclude failed applications or invalid environments except from the explicitly completed-test denominator.

## 5. Suggested Team Responsibilities

### Backend and verification

- case manager;
- project intake and validation;
- Semgrep and Bandit adapters;
- AST and context extraction;
- patch manager;
- Docker verification;
- SQLite trace storage;
- unit and integration testing.

### AI agents and orchestration

- LangGraph workflow;
- Assessment Agent;
- Patch Generation Agent;
- Feedback Interpretation Agent;
- Pydantic schemas;
- prompt templates and model configuration;
- retry and failure classification;
- agent-level testing.

### Frontend and research integration

- React dashboard;
- upload and project-selection interface;
- findings, patch and verification displays;
- report export;
- case-dataset documentation;
- experiment configuration and results collection;
- README, final report and presentation support.

### Required collaboration

- Backend and AI: finding, context and patch result schemas.
- Backend and frontend: API and verification response models.
- AI and frontend: retry and patch-review interface states.
- All three: case selection, experiment protocol, integration tests and final report.

## 6. GitHub Workflow

### Branches

- `main`: approved demonstration and final release.
- `develop`: integrated, tested work.
- `feature/<name>`: implementation.
- `fix/<name>`: defect correction.
- `experiment/<name>`: dataset or evaluation scripts.

### Milestones

Create milestones for:

1. 30-day prototype.
2. Feasibility pilot.
3. Final dataset.
4. Agent refinement.
5. Verification hardening.
6. Baseline experiments.
7. Hybrid evaluation.
8. Final report and demonstration.

### Issues

Each issue should include:

- proposal requirement or proposal-derived objective;
- expected output;
- dependencies;
- test plan;
- owner;
- milestone.

### Pull requests

Each pull request should:

- target `develop`;
- include focused tests;
- update directly related documentation;
- receive at least one teammate approval;
- include UI screenshots for frontend changes.

Conduct a short weekly progress review and update issue states before it.

## 7. Milestone Completion Criteria

A milestone is complete only when:

- code is integrated into `develop`;
- the feature passes focused tests;
- an end-to-end demonstration succeeds;
- important failure cases are tested;
- the proposal reference is documented;
- raw outputs or logs are retained where applicable;
- related documentation is updated;
- at least one teammate reviewed the change.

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

- the working prototype performs the proposal-defined workflow;
- project intake and Docker isolation are demonstrably safe;
- patches use validated unified diffs;
- a patch is verified only after both required test categories pass;
- feedback causes at most one eligible revision;
- all states and attempt outcomes are retained;
- approximately 10-20 authentic cases are evaluated if available;
- configurations A-D are compared under consistent conditions;
- all required metrics use explicit denominators;
- repeated runs and resource usage are documented;
- limitations are stated accurately;
- the frontend can display findings, patches and verification evidence;
- the final report and presentation reproduce the final repository and experimental data;
- no proposed result is presented as an implemented feature or achieved metric before evidence exists.
