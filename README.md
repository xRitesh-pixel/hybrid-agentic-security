# Hybrid Agentic Security

Starter implementation of the Python-focused hybrid agentic vulnerability
detection and patch-verification framework defined in
[PROJECT_ROADMAP.md](PROJECT_ROADMAP.md) and
[docs/finalproposal-1.pdf](docs/finalproposal-1.pdf).

## Contents

- [Project at a glance](#project-at-a-glance)
- [Prerequisites](#prerequisites)
- [GitHub workflow](#github-workflow)
- [Run the backend](#run-the-backend)
- [Run the frontend](#run-the-frontend)
- [Project intake and safety](#project-intake-and-safety)
- [Current capabilities](#current-capabilities)
- [Docker Compose](#docker-compose)
- [Verification checklist](#verification-checklist)
- [Project documents](#project-documents)

## Project at a glance

| Area | Status |
| --- | --- |
| Safe ZIP intake and workspace preparation | Implemented |
| Semgrep/Bandit scanning and persisted findings | Implemented |
| Bounded Python AST context and local assessment | Implemented |
| Patch application and Docker verification | Next backend milestone |
| Frontend scan and assessment workflow | Not connected yet |

## Prerequisites

| Tool | Needed for |
| --- | --- |
| Python 3.12 | Backend and tests |
| Node.js 20 | Frontend |
| Git | Repository workflow |
| Ollama for Windows | Local finding assessment |
| Docker Desktop | Future isolated verification milestone |

Docker is not required for current backend tests or API checks.

For local assessment, install [Ollama for Windows](https://ollama.com/download/windows)
and pull the default model once:

```powershell
ollama pull qwen2.5-coder:1.5b
```

## GitHub workflow

Pushes to any branch and pull requests targeting `main` run backend tests and
the frontend production build through GitHub Actions. For new features and
non-trivial fixes, use a short-lived branch such as `feature/<name>` or
`fix/<name>`, then open a pull request to `main`. CI runs with read-only
repository permissions and does not create project commits, push changes, or
publish releases. Dependabot checks backend, frontend, and GitHub Actions
dependencies weekly and opens update pull requests for review.

Require the **Backend tests** and **Frontend build** checks in the repository's
branch protection or ruleset settings to prevent merging to `main` when either
check fails.

## Run the backend

From the repository root:

```powershell
Set-Location backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The backend is available at `http://localhost:8000`.
Interactive API documentation is available at `http://localhost:8000/docs`.

Run backend tests from `backend/`:

```powershell
python -m pytest -q
```

## Run the frontend

In a separate terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Projects page connects to the backend and
accepts ZIP archives for project preparation.

## Project intake and safety

The API validates archive paths,
entry count, compressed and expanded sizes, and compression ratios before
extracting into `STORAGE_ROOT/workspaces/<project-id>`. Temporary uploaded ZIPs
are removed after intake; the archive filename and SHA-256 are retained in the
project record. No uploaded source code is executed.

| Intake limit | Maximum |
| --- | ---: |
| Compressed archive | 100 MiB |
| Expanded archive | 250 MiB |
| Entries | 15,000 |
| Individual file | 50 MiB |
| Compression ratio | 200:1 |

Symlinks, special files, encrypted entries, unsupported compression, and
unsafe paths are rejected. Workspace preparation is not an OS-level sandbox.

## Current capabilities

| Capability | How to use it | Current boundary |
| --- | --- | --- |
| Upload project | Projects page or `POST /api/projects/upload` | Extracts source; does not execute it |
| Run scanners | Create an analysis, then `POST /api/analyses/{id}/run` | Backend API only; scans prepared workspace |
| Assess finding | `POST /api/findings/{id}/assess` | Local Ollama only; Python findings with source lines |
| Review results | `GET /api/findings?analysis_id={id}` | Frontend display is not connected yet |
| Patch and verify | Not available yet | Next backend milestone |

There are no seeded projects, findings, analyses, patches, or test results.
The frontend does not simulate workflow outcomes.

## Docker Compose

After Docker Desktop is running:

```powershell
docker compose up --build
```

## Verification checklist

Use this as a first-run checklist; current pass results are in
[PROJECT_STATUS.md](PROJECT_STATUS.md).

- [ ] Run `python -m pytest -q` in `backend/`.
- [ ] Run `npm run build` in `frontend/`.
- [ ] Start the backend and confirm `/api/health` returns `{"status":"ok"}`.
- [ ] Upload a ZIP and confirm its prepared status in the Projects page.
- [ ] For local assessment, confirm Ollama has `qwen2.5-coder:1.5b`.

The backend sends assessment context only to loopback Ollama. Patch
application, feedback, and Docker verification are not implemented.

## Project documents

| Document | Purpose |
| --- | --- |
| [Project status](PROJECT_STATUS.md) | Completed work, verification, and next task |
| [Approved roadmap](PROJECT_ROADMAP.md) | Milestones, acceptance criteria, and final objectives |
| [Official proposal](docs/finalproposal-1.pdf) | Proposal source of truth |
| [Architecture](docs/architecture.md) | Components and trust boundaries |
| [API reference](docs/api.md) | Routes, limits, and workflow requirements |
| [Intake candidates](cases/project-intake/README.md) | Pinned upstream archives and license notes |
| [Flask feasibility case](cases/benchmarks/flask-cve-2023-30861/README.md) | Reproducible vulnerability test and scanner baseline |
