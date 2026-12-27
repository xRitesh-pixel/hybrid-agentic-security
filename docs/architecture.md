# Architecture

The application has a React/Vite frontend and a FastAPI backend. The API stores
projects, analyses, and normalized Semgrep/Bandit findings in a
SQLAlchemy-backed database. Analysis runs are synchronous and scan prepared
workspaces locally; scanner failures are recorded without persisting partial
findings.

The analysis package provides bounded Python AST context extraction for a
finding location. It confines source reads to the prepared workspace and does
not execute project code. Structured assessment uses a Pydantic-validated
response from a loopback-only Ollama endpoint; project source is not sent to a
hosted model. Patching and verification are not implemented. The frontend
does not yet initiate scans or display findings.
