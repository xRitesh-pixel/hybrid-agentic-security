# System Design

## 1. Design scope

This document describes the current repository architecture and the proposal-
derived target stages. It does not redesign the implementation or claim that
unimplemented proposal components exist.

## 2. System architecture

```mermaid
flowchart LR
    U[Operator] --> UI[React and Vite frontend]
    UI --> API[FastAPI backend]
    API --> DB[(SQLite and SQLAlchemy)]
    API --> IN[Project intake]
    IN --> WS[Prepared workspace]
    WS --> SC[Semgrep and Bandit]
    SC --> DB
    WS --> AST[AST context builder]
    AST --> AS[Assessment agent]
    AS --> OL[Loopback Ollama]
    OL --> AS
    AS --> DB
    AS --> PA[Patch proposal agent]
    PA --> OL
    PA --> DIFF[Unified diff validator]
    DIFF --> COPY[Disposable workspace copy]
    COPY --> VR[Docker verification runner]
    VR --> TEST[Security and regression tests]
    TEST --> FB[Feedback state and retry policy]
    FB --> DB
```

The proposed LangGraph orchestrator is not implemented. The repository currently
uses API handlers and a workflow scaffold rather than LangGraph.

## 3. Major components

| Component | Repository area | Responsibility | Status |
| --- | --- | --- | --- |
| Frontend | `frontend/src` | Projects, analyses, findings, patch review, verification, reports | Implemented; end-to-end demo pending |
| API | `backend/app/api` | Projects, analyses, findings, assessment, patch, feedback, reports | Implemented |
| Project intake | `backend/app/services/project_intake.py` | ZIP validation, safe extraction, workspace preparation | Implemented and tested |
| Scanner adapters | `backend/app/scanners` | Local Semgrep/Bandit execution and normalized findings | Implemented and tested |
| Static analysis | `backend/app/services/static_analysis.py` | Scanner orchestration and persisted finding preparation | Implemented and tested |
| AST context | `backend/app/analysis` | Path-confined and bounded source context | Implemented and tested |
| Assessment agent | `backend/app/agents/assessment_agent.py` | Structured loopback Ollama triage | Implemented and tested; model reliability limited |
| Patch agent | `backend/app/agents/patch_agent.py` | Patch proposal and application orchestration | Implemented and unit-tested; model flow uses mocked loopback Ollama; live patch flow unverified |
| Diff validator/applier | `backend/app/patching` | Unified-diff validation and disposable-copy application | Implemented and tested |
| Verification runners | `backend/app/verification` | Docker execution, test commands, environment-failure classification | Implemented and unit-tested; real Docker run pending |
| Feedback agent | `backend/app/agents/feedback_agent.py` | Retry eligibility and verification feedback persistence | Implemented and tested |
| Workflow scaffold | `backend/app/orchestration/workflow.py` | Deterministic workflow composition entry point | Partial scaffold imported only by itself; not wired to FastAPI routes or tested; references undefined `logger`; LangGraph not implemented |
| Database | `backend/app/database` | Projects, analyses, findings, proposals, and verification fields | Implemented |

## 4. Component interactions

### 4.1 Project intake

1. The frontend sends a multipart ZIP upload.
2. FastAPI validates the filename and streamed body size.
3. The intake service validates entries, paths, compression, and file limits.
4. Source is staged under the storage root and moved to a project workspace.
5. Project metadata and SHA-256 are stored in SQLite.

### 4.2 Scan and assessment

1. The operator creates an analysis for a project.
2. The API runs Semgrep and Bandit against the prepared workspace.
3. Findings are normalized and exact duplicates are removed.
4. The assessment API builds bounded AST context for a finding.
5. Assessment text is sent only to loopback Ollama.
6. Pydantic validates actionable, uncertain, or rejected output.
7. The decision and evidence are persisted on the finding.

### 4.3 Patch and verification

1. A finding with actionable assessment state generates a patch proposal.
2. The proposal is validated and stored for human review.
3. The reviewed proposal must match its stored diff and metadata.
4. The patch is applied to a disposable copy, not the original workspace.
5. The verification runner executes pytest commands; the current patch flow
   sends one `python -m pytest -q` command, so security and regression outcomes
   are not yet distinguished as separate categories.
6. Passed, failed, or incomplete state is persisted.
7. Diagnosable code-related failures may make an eligible finding retryable once;
   environment failures remain incomplete and do not trigger retry generation.
   Retry eligibility state is persisted, but no feedback-guided retry proposal
   generation path exists yet: the apply API rejects `retry: true` with HTTP 409.

## 5. High-level data flow

```mermaid
sequenceDiagram
    participant U as Operator
    participant F as React UI
    participant API as FastAPI
    participant DB as SQLite
    participant S as SAST tools
    participant L as Ollama
    participant P as Patch and Docker runners

    U->>F: Upload project ZIP
    F->>API: POST project archive
    API->>DB: Store project metadata
    API->>API: Validate and prepare workspace
    U->>F: Create and run analysis
    F->>API: POST run analysis
    API->>S: Run Semgrep and Bandit
    S-->>API: Scanner findings
    API->>DB: Store findings
    U->>F: Assess finding
    F->>API: POST assessment
    API->>API: Build bounded AST context
    API->>L: Send finding and context
    L-->>API: Structured assessment
    API->>DB: Store assessment
    U->>F: Request and review patch
    F->>API: POST proposal and apply
    API->>L: Request structured replacement if actionable
    L-->>API: Structured replacement and rationale
    API->>API: Build and validate unified diff
    API->>P: Apply to disposable copy and run verification
    P-->>API: Test and verification result
    API->>DB: Store verification and retry state
```

## 6. Database design

The database uses SQLite through SQLAlchemy. It retains project, analysis,
finding, patch-proposal, assessment, verification, and retry state.

```mermaid
erDiagram
    PROJECT ||--o{ ANALYSIS : has
    ANALYSIS ||--o{ FINDING : produces
    FINDING ||--o{ PATCH_PROPOSAL : has

    PROJECT {
        integer id PK
        string name
        text description
        string archive_name
        string archive_sha256
        datetime created_at
    }

    ANALYSIS {
        integer id PK
        integer project_id FK
        string status
        text error_message
        datetime created_at
    }

    FINDING {
        integer id PK
        integer analysis_id FK
        string title
        string severity
        string file_path
        string scanner
        string rule_id
        integer line_number
        text evidence
        string assessment_status
        float assessment_confidence
        text assessment_rationale
        json assessment_evidence
        string verification_status
        string verification_classification
        json verification_evidence
        integer retry_count
        boolean retry_eligible
    }

    PATCH_PROPOSAL {
        string id PK
        integer finding_id FK
        text patch_diff
        text rationale
        float confidence
        string proposal_model
        boolean requires_review
        datetime reviewed_at
        datetime applied_at
        datetime created_at
    }
```

## 7. Essential state model

```mermaid
stateDiagram-v2
    [*] --> Queued: Analysis created
    Queued --> Running: Scanner run started
    Running --> Completed: Findings persisted
    Running --> Failed: Scanner or persistence error
    Completed --> Uncertain: Insufficient evidence
    Completed --> Rejected: Not actionable
    Completed --> Actionable: Assessment approved
    Actionable --> PatchGenerated: Valid unified diff
    PatchGenerated --> PatchApplicationFailed: Application or syntax failure
    PatchGenerated --> PatchedUnverified: Applied to disposable copy
    PatchedUnverified --> Verified: Security and regression checks pass
    PatchedUnverified --> FailedVerification: Eligible code/test failure
    PatchedUnverified --> Incomplete: Environment or setup failure
    FailedVerification --> PatchGenerated: One eligible retry
    Incomplete --> [*]
    Verified --> [*]
```

Environment failures do not become patch success or code/test failures.

## 8. Design decisions

- **Local source preparation:** uploaded source is extracted outside the
  application's direct execution path and under an isolated project workspace.
- **Scanner as evidence:** scanner results remain supporting evidence, not proof
  of exploitability.
- **Loopback model access:** Ollama is restricted to the local loopback endpoint.
- **Structured output:** Pydantic validation controls assessment and patch
  response shape.
- **Disposable application:** patches are applied to temporary copies and must
  not modify the original prepared workspace.
- **Human review:** normal application requires review and proposal payload
  matching.
- **Safe failure classification:** unavailable Docker, dependencies, or test
  setup are incomplete rather than repair success or failure.
- **Replaceable tools:** scanner, model, and verification interfaces are modular
  for maintainability.

## 9. Trust boundaries

- ZIP uploads are untrusted and undergo size, path, link, and archive validation.
- Prepared workspaces are not OS-level sandboxes.
- Source is not executed during intake, scanning, or AST context extraction.
- Assessment context is bounded and sent only to loopback Ollama.
- Docker verification must use network isolation and resource limits.
- Patch success requires independent test evidence; model explanations and
  confidence values are not sufficient verification.

## 10. Current implementation status

Implemented and tested:

- Intake and prepared workspaces.
- Semgrep/Bandit execution and persisted normalized findings.
- Bounded AST context and loopback assessment.
- Unified diff validation and disposable-copy application.
- Feedback/retry state and patch APIs.
- Frontend analyses, findings, patch, verification, and report surfaces.

Implemented but not accepted end-to-end:

- Patch generation and Docker verification.
- Calibrated model success/retry demonstrations.
- Real Docker daemon execution.
- Feedback-guided retry proposal generation and apply-API support for `retry: true`.
- Separate security-test and regression-test verification categories in the patch flow.
- Workflow scaffold wiring into API routes; `backend/app/orchestration/workflow.py` is currently unused.

Not implemented:

- LangGraph orchestration.
- A-D research configurations.
- The long-term case dataset and metric comparison.
- Authentication and multi-user operation.
