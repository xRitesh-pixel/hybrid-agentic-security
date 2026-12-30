# Product Requirements Document

## Document status

This document summarizes the supervisor-review scope from the approved proposal
and roadmap. It does not represent supervisor approval or completion of proposed
features. Dates and achievements are based only on repository evidence.

## Problem statement

Static vulnerability scanners identify potentially insecure code, but findings
require context, patch generation does not prove that a fix is effective, and
regression testing is needed to preserve existing behavior. The project provides
a Python-focused platform that combines safe project intake, Semgrep and Bandit
findings, bounded AST context, structured LLM assessment and patch proposals,
disposable patch application, independent test verification, and traceable
results.

## Project objectives

1. Accept Python projects or prepared, version-pinned vulnerability cases.
2. Run Semgrep and Bandit and preserve normalized findings.
3. Extract bounded, path-confined Python AST context.
4. Classify findings as actionable, uncertain, or rejected.
5. Generate minimal unified-diff patches for actionable findings.
6. Apply patches only to disposable copies of prepared workspaces.
7. Run targeted security and available regression tests in restricted Docker
   execution.
8. Allow at most one eligible feedback-guided patch revision.
9. Preserve findings, patches, commands, test outcomes, and verification states.
10. For the complete research project, compare static-only, LLM-only,
    scanner-assisted single-pass, and hybrid configurations using explicit
    metrics.

Passing a finite test suite is evidence under selected conditions, not proof of
universal security.

## Intended users

- Project team members operating the prototype.
- Supervisors and reviewers evaluating the approved workflow.
- Developers inspecting findings and proposed patches.
- Researchers preparing and repeating version-pinned vulnerability cases.

Authentication and multi-user authorization are outside the current prototype
scope.

## Proposed features

| Feature | Proposed state | Current repository status |
| --- | --- | --- |
| Project ZIP intake | Proposed and required | Implemented and tested |
| Semgrep/Bandit scanning | Proposed and required | Implemented and tested |
| Bounded AST context | Proposed and required | Implemented and tested |
| Structured finding assessment | Proposed and required | Implemented with loopback Ollama; model reliability remains limited |
| Unified-diff patch generation | Proposed and required | Implemented; end-to-end model patch flow remains unverified |
| Disposable-copy patch application | Proposed and required | Implemented and unit-tested |
| Docker security/regression verification | Proposed and required | Runner implemented; real Docker daemon acceptance remains pending |
| Feedback-guided one-retry policy | Proposed and required | Retry eligibility, attempt limit, and environment-failure rules are implemented and unit-tested; feedback-guided retry patch regeneration and a real success/retry demo remain pending |
| Traceable report/export state | Proposed and required | Report and verification APIs/UI are implemented; no full workflow acceptance exists |
| LangGraph orchestration | Proposed | Not implemented |
| A-D research configurations | Proposed | Not implemented |
| Authentic 10-20-case dataset | Proposed/long-term | Not available; one Flask feasibility case exists |

## Project scope

The current prototype scope is a local Python application with:

- A React/Vite frontend.
- A FastAPI and SQLite backend.
- Semgrep and Bandit.
- Python `ast` context extraction.
- A replaceable local Ollama model interface.
- Unified-diff validation and disposable workspace copies.
- Docker verification interfaces and local fallback behavior for tests.
- JSON report and verification views.

## Exclusions

The prototype does not include:

- Authentication or multi-user operation.
- Production deployment or distributed jobs.
- A complete code-property graph.
- A 10-20-case final dataset.
- Configuration A-D evaluation scripts.
- Statistical reporting or production analytics.
- Advanced repository indexing.
- A claim of universal vulnerability protection.

## Success criteria

### Prototype success criteria

1. Documented commands start the backend and frontend.
2. The frontend builds successfully.
3. Project upload, scanner execution, assessment, patch review, and verification
   states behave consistently.
4. A verified demo uses a controlled vulnerable fixture and reports actual
   outcomes.
5. Environment failures are visibly incomplete rather than patch success or
   failure.
6. One initial attempt and at most one eligible retry are enforced.
7. Existing test results are accurately recorded.

The real Docker daemon and complete upload-to-verify demonstration are currently
unverified. These criteria must not be reported as complete until evidence exists.

### Long-term research success criteria

- Approximately 10-20 authentic cases if available.
- Predefined ground truth and explicit metric denominators.
- Four evaluation configurations run consistently.
- Raw counts, repeated runs, resource use, and limitations retained.
- Completion remains subject to supervisor clarification and available
  infrastructure.

## Limitations

- Docker Desktop CLI availability does not prove that the daemon is running.
- The current Ollama 1.5B model has not demonstrated reliable triage separation.
- Synthetic model calibration is not end-to-end repair evidence.
- The Flask case is a regression oracle and scanner baseline, not a repair dataset.
- The prepared workspace is not an OS-level sandbox.
- The repository may contain unverified or incomplete changes in the working tree.
