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

Open `http://localhost:5173`.
Set `VITE_API_BASE_URL` if the backend runs at an address other than
`http://localhost:8000`.

## Docker Compose

After Docker Desktop is running:

```powershell
docker compose up --build
```

## Verification of the current foundation

1. Confirm `/api/health` returns `{"status":"ok"}`.
2. Run `python -m pytest -q` in `backend/`.
3. Run `npm run build` in `frontend/`.

The upload, scanner, AST assessment, patch, feedback, and Docker verification
workflow is not implemented. Those features remain within the first or later
prototype milestones and should not be assumed available.

## Project documents

- [Approved project roadmap](PROJECT_ROADMAP.md)
- [Official proposal](docs/finalproposal-1.pdf)
- [Project status](PROJECT_STATUS.md)
- [Architecture notes](docs/architecture.md)
- [API notes](docs/api.md)
