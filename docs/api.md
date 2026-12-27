# API

Run the backend from `backend/` with `uvicorn app.main:app --reload`.

## Contents

- [Endpoint index](#endpoint-index)
- [Project archive upload](#project-archive-upload)
- [Static analysis](#static-analysis)
- [Finding assessment](#finding-assessment)
- [Common errors](#common-errors)

## Endpoint index

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Health check |
| GET | `/api/projects` | List projects |
| POST | `/api/projects` | Create a project (`name`, optional `description`) |
| POST | `/api/projects/upload` | Validate and prepare a project from a ZIP (`name`, optional `description`, `file`) |
| GET | `/api/analyses` | List analysis records |
| POST | `/api/analyses` | Create a queued analysis record (`project_id`) |
| POST | `/api/analyses/{id}/run` | Run Semgrep and Bandit on a prepared project workspace |
| GET | `/api/findings?analysis_id={id}` | List findings for an analysis |
| POST | `/api/findings/{id}/assess` | Assess one Python finding with the local Ollama model |

Interactive API documentation is available at `/docs` while the backend runs.

## Project archive upload

`POST /api/projects/upload` accepts `multipart/form-data`. The `file` field must
be a ZIP archive and `name` must be a non-blank project name. The optional
`description` is limited to 2,000 characters.

The API rejects invalid ZIPs, encrypted entries, symlinks, special files,
unsupported compression, unsafe or colliding paths, and archives over these
limits:

| Limit | Maximum |
| --- | ---: |
| Compressed archive | 100 MiB |
| Entries | 15,000 |
| Expanded archive | 250 MiB |
| Single file | 50 MiB |
| Compression ratio | 200:1 |
| Entry path length | 240 characters |

Successful uploads are extracted under
`STORAGE_ROOT/workspaces/<project-id>`. A single common repository root folder
is removed during extraction. The temporary uploaded archive is deleted after
processing; the project record retains the archive filename and SHA-256.
`workspace_ready` indicates whether the corresponding workspace directory is
present. `STORAGE_ROOT` defaults to the repository's `storage/` directory and
can be overridden through the environment.

Responses use `413` for size and expansion limits and `422` for invalid archive
content. This endpoint only prepares source files. It does not scan, install
dependencies, or execute uploaded code, and the workspace is not an OS-level
sandbox. The request body is capped while being received (101 MiB including
multipart overhead), so oversized chunked requests are rejected as well.

## Static analysis

Create an analysis for a project, then call
`POST /api/analyses/{id}/run`. The analysis must be queued and the project must
have a prepared workspace at `STORAGE_ROOT/workspaces/<project-id>`. The
endpoint runs Semgrep (`p/python`) and Bandit synchronously, stores normalized
findings (removing exact duplicate scanner records), and returns the completed
analysis. Finding responses include scanner and rule IDs, canonical and native
severities, source line, confidence, and bounded evidence.

Scanner executables must be on the backend `PATH` or in its virtual
environment. A scanner error marks the analysis failed, stores the error, and
does not persist partial findings. The source is scanned locally; Semgrep may
retrieve its configured ruleset. The workflow does not install project
dependencies or execute project code, and Semgrep metrics are disabled.

## Finding assessment

`POST /api/findings/{id}/assess` builds bounded AST context from the finding's
Python source file, sends the finding and context to Ollama at
`http://127.0.0.1:11434`, validates the response against a Pydantic schema, and
persists the decision, confidence, rationale, evidence, and model name on the
finding. Decisions are `actionable`, `uncertain`, or `rejected`; they are
triage output, not proof that a vulnerability exists or is fixed.

Install Ollama locally and pull the default model with
`ollama pull qwen2.5-coder:1.5b`. `ASSESSMENT_MODEL` and
`ASSESSMENT_TIMEOUT_SECONDS` can configure the model and timeout. The
assessment client is intentionally restricted to loopback, so project context
is not sent to a hosted model; `:cloud` model tags and environment HTTP proxies
are disabled. Missing models, unavailable Ollama, malformed output, or
unavailable source context return explicit errors and do not save an
assessment. The model receives no tool access; neither it nor the scanner
executes uploaded project code.

## Common errors

| Status | Meaning |
| ---: | --- |
| `404` | Project, analysis, or finding does not exist |
| `409` | Analysis is not queued, or the required prepared workspace is missing |
| `413` | Upload exceeds a configured size or expansion limit |
| `422` | Invalid archive or unusable Python source context |
| `500` | Scanner execution or result persistence failed |
| `503` | Local Ollama is unavailable or assessment configuration is invalid |
