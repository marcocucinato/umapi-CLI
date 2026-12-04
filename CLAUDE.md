# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

umapi-CLI is a lightweight Python CLI toolkit for exporting Adobe Admin Console data (users and groups) via Adobe's User Management API (UMAPI). The scripts authenticate using OAuth Server-to-Server (S2S) credentials and output CSV and JSON files. They are distributed as standalone Windows executables built with PyInstaller.

## Commands

### Running the scripts locally

```bash
# Export users
python umapi-getusers.py --config config.json --out adobe_users [--group "Group Name"] [--domain example.com]

# Export groups
python umapi-getgroups.py --config config.json --out adobe_groups
```

### Installing dependencies

```bash
pip install -r requirements.txt
```

### Building Windows executables (as CI does)

```bash
pip install pyinstaller
pip install -r requirements.txt
pyinstaller --onefile umapi-getusers.py
pyinstaller --onefile umapi-getgroups.py
pyinstaller --onefile umapi-todb.py
```

The CI pipeline (`.github/workflows/build.yml`) runs this on tag push and packages all three EXEs plus `config.json` into `windows-exe-{tag}.zip` as a GitHub Release.

## Architecture

### Shared library: `umapi_lib.py`

All reusable logic lives here. New commands should import from it rather than duplicating code.

| Function | Purpose |
|---|---|
| `load_config(path)` | Load `config.json` credentials |
| `build_connection(config)` | Authenticate and return a `umapi_client.Connection` |
| `get_users(conn, group, domain)` | Fetch and normalize all users; returns `List[Dict]` |
| `get_groups(conn)` | Fetch and normalize all groups; returns `List[Dict]` |
| `write_json(data, path)` | Write `List[Dict]` as pretty-printed JSON |
| `write_csv(data, fieldnames, path)` | Write `List[Dict]` as CSV; list values are joined with `;` |

Private helpers `_normalize_user` and `_normalize_group` define the exact fields returned by `get_users` / `get_groups`.

### CLI scripts

Each script is a thin CLI wrapper: parse args → call `umapi_lib` functions → print paths.

**umapi-getusers.py** — optional `--group` and `--domain` flags filter the user query server-side. Fields: `id`, `email`, `username`, `domain`, `status`, `type`, `firstname`, `lastname`, `country`, `businessAccount`, `orgSpecific`, `groups`.

**umapi-getgroups.py** — fetches all groups/profiles. Fields: `type`, `groupId`, `groupName`, `memberCount`, `adminGroupName`, `productName`, `licenseQuota`, `singleApp`, `profileGroupName`, `userGroupName`, `contractName`.

**umapi-todb.py** — fetches both users and groups and appends them to a SQLite database (`--db adobe.db`). Each run shares a UTC ISO 8601 `extracted_at` timestamp across both tables and an `extractions` record, including empty runs. Existing databases gain the timestamp column; legacy rows retain `NULL`. Each extraction is committed atomically. The `groups` column on each user row is stored as a JSON string (queryable via SQLite's `json_each`). Accepts the same user-only `--group` / `--domain` filters as `umapi-getusers.py`. `product_assignments_by_domain` counts profile assignments per extraction/domain/product, and `product_assignments_by_domain_latest` shows only the latest extraction. Membership joins must match extraction timestamps as well as group names.

### Adding a new command

1. Add a `get_<entity>(conn, ...)` function and a `_normalize_<entity>` helper to `umapi_lib.py`.
2. Create `umapi-get<entity>.py` following the same CLI wrapper pattern.
3. Add a PyInstaller step for the new script in `.github/workflows/build.yml`.

## Configuration

`config.json` (not committed with real credentials) must contain:

```json
{
  "client_id": "YOUR_OAUTH_S2S_CLIENT_ID",
  "client_secret": "YOUR_OAUTH_S2S_CLIENT_SECRET",
  "org_id": "YOUR_ORG_ID@AdobeOrg"
}
```

Test configs with org-specific credentials live in `test/` and are git-ignored from production use.

## Releasing

`umapi_lib.__version__` defines the application version shared by all three
commands through `--version` (no config required). Update it to match the
release tag without its `v` prefix before tagging.

Push a git tag to trigger the GitHub Actions build and create a release:

```bash
git tag v2.1.0
git push origin v2.1.0
```
