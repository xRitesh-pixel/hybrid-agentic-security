# Project Intake Candidates

This folder contains one pinned source ZIP per unique GitHub repository supplied
for project-intake preparation. The duplicate FastAPI URL was consolidated.
Each archive retains the upstream license file and is identified by its exact
source commit in `manifest.json`.

These are real upstream source snapshots for testing intake and archive
preparation. They are **not themselves verified vulnerability cases**: do not
treat their current default-branch contents as vulnerable. The first
version-pinned feasibility case is maintained separately at
`cases/benchmarks/flask-cve-2023-30861/`.

The archives are ignored by Git to avoid committing third-party source bundles.
Their URLs, commit pins, licenses, and SHA-256 checksums are recorded in the
manifest. No project code was executed while preparing them.

The SPDX identifiers in the manifest describe each repository's main license,
not necessarily every bundled component. Some snapshots contain additional
third-party license files or notices; these are preserved inside the archives.
For example, the Requests snapshot includes its `NOTICE` file.

The Requests snapshot includes two relative symlinks under `tests/certs/`.
Archive preparation must account for symlinks explicitly rather than extracting
them blindly.
