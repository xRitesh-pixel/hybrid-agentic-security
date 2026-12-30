# Software Requirements Specification

## Document scope

This specification derives requirements from the approved proposal and roadmap.
Requirements are labeled as proposed even before implementation. Statuses are
based on repository code and recorded verification evidence.

Status values:

- **Implemented**: source and interfaces exist.
- **Implemented and tested**: implementation has focused or automated tests.
- **Verified**: a live or reproducible result is recorded.
- **Pending**: no supporting implementation or evidence is available.
- **Proposed**: required by the proposal but not implemented.

## 1. User roles

| Role | Scope |
| --- | --- |
| Operator | Uploads projects, creates/runs analyses, assesses findings, reviews patches |
| Reviewer | Reviews patch diffs and verification outcomes |
| Researcher | Prepares cases and evaluation data in the complete project |
| Supervisor | Reviews prototype status and limitations |

Authentication and role authorization are excluded from the current prototype.

## 2. Functional requirements

| ID | Requirement | Status | Acceptance criterion |
| --- | --- | --- | --- |
| FR-01 | The system shall accept ZIP uploads for supported Python projects. | Implemented and tested | Valid ZIPs are prepared under the project workspace; unsafe archives are rejected |
| FR-02 | The system shall extract source only into a separate prepared workspace. | Implemented and tested | Traversal, absolute paths, symlinks, and unsafe archive contents are rejected |
| FR-03 | The system shall run Semgrep and Bandit on prepared workspaces. | Implemented and tested | Scanner findings or controlled errors are persisted and exposed |
| FR-04 | The system shall normalize and deduplicate scanner findings. | Implemented and tested | Exact duplicate scanner records are removed |
| FR-05 | The system shall extract bounded Python AST context. | Implemented and tested | Context is confined to the workspace and bounded in scope and size |
| FR-06 | The system shall validate assessment decisions. | Implemented and tested | Only actionable, uncertain, or rejected states are accepted |
| FR-07 | Assessment shall use a loopback Ollama service. | Implemented and tested | Context is sent only to the configured loopback endpoint |
| FR-08 | The system shall generate minimal unified diffs for actionable findings. | Implemented; end-to-end verification pending | Patch output is Pydantic-validated and represented as a unified diff |
| FR-09 | The system shall validate unified diffs before application. | Implemented and tested | Unsafe paths, malformed hunks, and invalid diffs are rejected |
| FR-10 | The system shall apply patches only to a disposable copy. | Implemented and tested | The original prepared workspace remains unchanged |
| FR-11 | The system shall require human review before normal patch application. | Implemented | A reviewed proposal payload must match the persisted proposal |
| FR-12 | The system shall execute targeted security tests and available regression tests. | Implemented interface; real Docker verification pending | Docker and test interfaces classify passed, failed, and incomplete outcomes |
| FR-13 | Verification shall distinguish code/test failures from environment failures. | Implemented and tested | Environment failures remain incomplete and are not patch success/failure |
| FR-14 | The system shall permit at most one feedback-guided retry. | Implemented and tested for the retry limit; feedback-guided retry regeneration pending | Retry eligibility and attempt-limit logic are tested; the apply API rejects `retry: true` because no retry proposal can be generated yet |
| FR-15 | Environment or infrastructure failures shall not trigger retry eligibility. | Implemented and tested | Environment-failure feedback leaves retry eligibility false |
| FR-16 | The system shall retain findings and patch/verification state. | Implemented | Project, analysis, finding, patch, verification, and retry fields persist in SQLite |
| FR-17 | The frontend shall display project, analysis, finding, patch, verification, and report states. | Implemented | Relevant pages use real API responses and honest empty/error states |
| FR-18 | The system shall coordinate three agent roles and LangGraph orchestration. | Proposed | Pending; no LangGraph implementation exists |
| FR-19 | The system shall execute the A-D research configurations. | Proposed | Pending |
| FR-20 | The system shall calculate the approved research metrics. | Proposed | Pending; explicit denominators and raw-result storage are required |
| FR-21 | The system shall provide a five-case feasibility pilot. | Proposed/partial | Pending; one Flask feasibility case is currently documented |
| FR-22 | The system shall evaluate approximately 10-20 authentic cases if available. | Proposed | Pending and conditional |

## 3. Non-functional requirements

| ID | Requirement | Status | Acceptance criterion |
| --- | --- | --- | --- |
| NFR-01 | Python source shall not execute during intake or static context extraction. | Implemented and tested | Intake/scanner/context components do not execute uploaded project code |
| NFR-02 | Assessment context shall be restricted to loopback Ollama. | Implemented and tested | Hosted model tags and environment proxies are disabled |
| NFR-03 | Docker verification shall use a pinned/allowed image. | Implemented | Verification refuses unconfigured or mismatched images |
| NFR-04 | Docker verification shall restrict network access and resources. | Implemented interface | Network is disabled and CPU/memory limits are configured |
| NFR-05 | Patch application shall preserve the original workspace. | Implemented and tested | Original source hash/content remains unchanged in patch tests |
| NFR-06 | Structured LLM output shall be validated. | Implemented | Assessment and patch output use validated schemas |
| NFR-07 | Tool/model/case information shall be traceable. | Partially implemented | APIs retain model, finding, patch, and verification fields |
| NFR-08 | Environment failures shall remain incomplete. | Implemented and tested | No environment failure is converted to success or code failure |
| NFR-09 | Confidence shall be descriptive, not calibrated probability. | Proposed; implementation uses confidence fields | Documentation and UI shall not present confidence as calibrated accuracy |
| NFR-10 | The system shall be reproducible through documented setup commands. | Implemented partially | README and CI cover setup/build/tests; Docker and full demo commands need completion |
| NFR-11 | Frontend and backend builds shall be repeatable. | Verified | `python -m pytest -q`: 64 passed; `npm run build`: production build passed (recorded 2026-12-30) |
| NFR-12 | The interface shall use honest loading, empty, success, and error states. | Implemented partially | UI surfaces distinguish absent data and failures without seeded or simulated results |
| NFR-13 | Source context shall remain bounded. | Implemented and tested | AST context extraction has size and scope limits |
| NFR-14 | The system shall distinguish verified repair from finite-test success. | Proposed | Reports shall state test conditions and limitations |

## 4. System constraints

- Primary implementation language: Python 3.12 for the current environment.
- Proposal baseline: Python 3.11 or newer.
- Backend: FastAPI, SQLAlchemy, SQLite.
- Frontend: React/Vite.
- Static tools: Semgrep and Bandit.
- Structured output: Pydantic.
- LLM: replaceable open-weight or local model interface; current tests use
  Ollama 1.5B/7B models.
- Patch format: minimal unified diff.
- Verification: Docker with restricted networking and resource limits.
- Storage: local SQLite database and prepared workspace directories.
- Proposed orchestration: LangGraph, but not implemented.

The 30-day prototype is not a complete research-evaluation period.

## 5. External dependencies

| Dependency | Required use | Current state |
| --- | --- | --- |
| Ollama | Local assessment and patch generation | Both 1.5B and 7B models are installed; real patch flow remains unverified |
| Docker Desktop | Restricted verification | CLI installed; daemon unavailable during the recorded check |
| Semgrep | Static scanning | Local executable available in the environment |
| Bandit | Static scanning | Local executable available in the environment |
| SQLite | Project/result persistence | Implemented |
| Git | Case and repository provenance | Available |

## 6. Requirement acceptance criteria

- A requirement marked Implemented requires code and relevant interface evidence.
- A requirement marked Tested requires focused or automated test evidence.
- A requirement marked Verified requires a live, reproducible, or recorded result.
- Pending and Proposed items shall not be described as complete.
- Environment failures and unavailable tools shall remain incomplete rather than
  inferred as patch failures or successes.

## 7. Requirements requiring supervisor clarification

- Whether LangGraph is mandatory for the prototype or for the final project.
- Whether Docker execution is mandatory for the supervisor demonstration.
- Final model selection and reproducible inference settings.
- Finding-level versus case-level detection metrics.
- Required five-case pilot size and exact 10-20-case scope.
- Minimum repeated-run count for nondeterministic model evaluation.
- Whether the fixed commit or reference patch may be available to any evaluation
  configuration.
- Acceptance evidence required for the prototype to be considered demonstrated.
