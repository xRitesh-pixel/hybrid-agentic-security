# Architecture

## Contents

- [Current workflow](#current-workflow)
- [Components](#components)
- [Trust boundaries](#trust-boundaries)
- [Planned next stage](#planned-next-stage)

## Current workflow

```mermaid
flowchart LR
    U[Project ZIP] --> I[Validate and extract]
    I --> W[Prepared workspace]
    W --> S[Semgrep and Bandit]
    S --> F[(Persisted findings)]
    F --> C[Bounded Python AST context]
    C --> A[Assessment API]
    A --> O[Loopback-only Ollama]
    O --> V[Pydantic validation]
    V --> F
    UI[React frontend] --> API[FastAPI]
    API --> I
    API --> S
    API --> A
```

The scanner and assessment APIs work, but the frontend does not yet invoke them
or display their results.

## Components

| Component | Responsibility | State |
| --- | --- | --- |
| React/Vite | Project intake and workspace shell | Intake connected; analysis UI pending |
| FastAPI | Project, analysis, finding, and assessment routes | Scanner and assessment APIs implemented |
| SQLAlchemy/SQLite | Projects, analyses, normalized findings, and assessment output | Implemented |
| Semgrep/Bandit | Local static scans of prepared workspaces | Implemented |
| AST context builder | Bounded, path-confined Python context at finding locations | Implemented |
| Ollama | Local structured finding triage | Qwen2.5-Coder 1.5B; loopback only |
| Patch and verification runners | Safe patching and isolated tests | Not implemented |

## Trust boundaries

- ZIP intake validates paths, file types, and expansion limits before extracting.
- Upload, scanning, and AST parsing do not execute project code.
- AST reads must resolve inside the prepared workspace and stay within byte and
  excerpt limits.
- Assessment sends only bounded finding context to `127.0.0.1`; hosted Ollama
  models and environment HTTP proxies are disabled.
- An assessment is triage, not proof that a finding is exploitable or fixed.
- Prepared workspaces are not OS-level sandboxes.
- Future patching and verification must use disposable copies and a restricted
  container; those boundaries are not implemented yet.

## Planned next stage

```mermaid
flowchart LR
    F[Actionable finding] --> D[Validate unified diff]
    D -->|valid| T[Apply to disposable copy]
    T --> C[Restricted Docker tests]
    C --> R[Persist verification result]
    D -->|invalid| E[Reject patch]
    C -->|environment failure| I[Mark incomplete]
```

See the [approved roadmap](../PROJECT_ROADMAP.md) and
[current project status](../PROJECT_STATUS.md) for milestones and acceptance
checks.
