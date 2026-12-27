# Hybrid Agentic Security

Starter implementation of the Python-focused hybrid agentic vulnerability
detection and patch-verification framework defined in
[PROJECT_ROADMAP.md](PROJECT_ROADMAP.md) and
[docs/finalproposal-1.pdf](docs/finalproposal-1.pdf).

## Prerequisites

- Python 3.12
- Node.js 20
- Git
- Docker Desktop for container verification

Docker Desktop is required for the verification milestone. It is not needed for
the current API health check and backend unit tests.

For local assessment, install [Ollama for Windows](https://ollama.com/download/windows)
and pull the default model:

```powershell
ollama pull qwen2.5-coder:1.5b
```

## Backend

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

## Frontend

In a separate terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Projects page connects to the backend and
accepts ZIP archives for project preparation. The API validates archive paths,
entry count, compressed and expanded sizes, and compression ratios before
extracting into `STORAGE_ROOT/workspaces/<project-id>`. Temporary uploaded ZIPs
are removed after intake; the archive filename and SHA-256 are retained in the
project record. No uploaded source code is executed.

The current upload limits are 100 MiB compressed, 250 MiB expanded, 15,000
entries, 50 MiB per file, and a 200:1 maximum compression ratio. Symlinks,
special files, encrypted entries, unsupported compression, and unsafe paths
are rejected. This workspace preparation is not a security sandbox or an
analysis run.

There are no seeded projects, findings, analyses, patches, or test results.
The backend exposes a synchronous analysis-run API backed by Semgrep and
Bandit, and stores their normalized findings. The frontend does not yet invoke
that API. A bounded AST context builder is available for Python findings;
structured assessment runs with a local Ollama model. Patch generation,
verification, and evaluation are not implemented.

## Docker Compose

After Docker Desktop is running:

```powershell
docker compose up --build
```

## Verification

1. Run `python -m pytest -q` in `backend/`.
2. Run `npm run build` in `frontend/`.
3. Run the backend and confirm `/api/health` returns `{"status":"ok"}`.
4. Upload a ZIP through the Projects page and verify its prepared status and
   archive name in the project list.

The analysis-run API currently scans a prepared workspace only. The frontend
does not yet initiate scans or display findings/assessment results. The
backend's AST assessment uses a local Ollama model and does not send source
context to hosted services. Patch application, feedback, and Docker
verification workflows are not implemented. The frontend does not simulate
these steps or present sample outcomes as real results.

## Project documents

- [Approved project roadmap](PROJECT_ROADMAP.md)
- [Official proposal](docs/finalproposal-1.pdf)
- [Project status](PROJECT_STATUS.md)
- [Architecture notes](docs/architecture.md)
- [API notes](docs/api.md)
- [Project-intake candidate archive manifest](cases/project-intake/README.md)
- [Verified Flask feasibility benchmark](cases/benchmarks/flask-cve-2023-30861/README.md)
