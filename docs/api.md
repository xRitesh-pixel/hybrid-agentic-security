# API

Run the backend from `backend/` with `uvicorn app.main:app --reload`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Health check |
| GET | `/api/projects` | List projects |
| POST | `/api/projects` | Create a project (`name`, optional `description`) |
| GET | `/api/analyses` | List analysis records |
| POST | `/api/analyses` | Create a queued analysis record (`project_id`) |
| GET | `/api/findings?analysis_id={id}` | List findings for an analysis |

Interactive API documentation is available at `/docs` while the backend runs.
