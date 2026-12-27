# Project Intake Candidates

## Contents

- [Purpose and status](#purpose-and-status)
- [Manifest and licensing](#manifest-and-licensing)
- [Safe handling](#safe-handling)

## Purpose and status

This folder contains pinned upstream source archives for testing project intake
and safe extraction.

| Item | Status |
| --- | --- |
| Unique upstream repositories | 7 |
| Duplicate FastAPI URL | Consolidated |
| Commit and archive metadata | `manifest.json` |
| Vulnerability ground truth | Not included |
| Git tracking of source ZIPs | Ignored |

These are real source snapshots, **not verified vulnerable cases**. Do not
assume a repository's default branch or current contents are vulnerable. The
version-pinned feasibility case is maintained separately in
[`../benchmarks/flask-cve-2023-30861/`](../benchmarks/flask-cve-2023-30861/).

## Manifest and licensing

The manifest records each archive's upstream URL, exact commit, main SPDX
license identifier, and SHA-256 checksum. Each ZIP retains its upstream license
file. SPDX identifiers cover the repository's main license only; archives may
contain additional third-party components, notices, or license files. The
Requests snapshot, for example, retains its `NOTICE` file.

## Safe handling

- [x] No project code was executed while preparing the archives.
- [x] Third-party source ZIPs are excluded from Git.
- [ ] Review archive contents and licenses before using a candidate in a
  benchmark or redistributing it.
- [ ] Treat archive paths and links as untrusted input.

The Requests snapshot includes two relative symlinks under `tests/certs/`.
Intake must reject or otherwise explicitly handle symlinks; never extract them
blindly.
