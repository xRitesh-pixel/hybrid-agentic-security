# Architecture

The starter application has a React/Vite frontend and a FastAPI backend. The API
stores projects, analysis records, and findings in a SQLAlchemy-backed database.

Scanner adapters, agent entry points, patch handling, and verification runners
are intentionally scaffolds: they do not execute scans, apply changes, or run
uploaded code. Configure and review the operational security boundaries before
implementing those workflows.
