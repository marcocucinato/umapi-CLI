# Copilot Instructions for umapi-CLI

umapi-CLI is a lightweight Python CLI toolkit for exporting Adobe Admin Console
data (users and groups) via Adobe's User Management API (UMAPI). Scripts
authenticate with OAuth Server-to-Server (S2S) credentials and output CSV/JSON
(and optionally SQLite). They are distributed as standalone Windows
executables built with PyInstaller.

## Commands

CI uses Python 3.11.

Install dependencies:
```bash
pip install -r requirements.txt
```

Run scripts locally:
```bash
# Export users
python umapi-getusers.py --config config.json --out adobe_users

# Export groups
python umapi-getgroups.py --config config.json --out adobe_groups

# Export users and groups into a SQLite database
python umapi-todb.py --config config.json --db adobe.db
```

Add `--group "Group Name"` and/or `--domain example.com` to either user
export command to filter users.

Build Windows executables on Windows (mirrors CI):
```bash
pip install pyinstaller
pip install -r requirements.txt
pyinstaller --onefile umapi-getusers.py
pyinstaller --onefile umapi-getgroups.py
pyinstaller --onefile umapi-todb.py
```

There is no test suite or linter configured in this repo — do not invent one
unless asked.

CI (`.github/workflows/build.yml`) runs on tag push (`windows-latest`),
builds all three EXEs via PyInstaller, and zips them with `config.json` into a
GitHub Release asset named `windows-exe-{tag}.zip`.

## Architecture

### Shared library: `umapi_lib.py`

All reusable logic lives here. CLI scripts are thin wrappers; new logic
should go into `umapi_lib.py`, not be duplicated across scripts.

| Function | Purpose |
|---|---|
| `load_config(path)` | Load `config.json` credentials |
| `build_connection(config)` | Authenticate (OAuth S2S) and return a `umapi_client.Connection` |
| `get_users(conn, group, domain)` | Fetch and normalize all users; returns `List[Dict]` |
| `get_groups(conn)` | Fetch and normalize all groups; returns `List[Dict]` |
| `write_json(data, path)` | Write `List[Dict]` as pretty-printed JSON |
| `write_csv(data, fieldnames, path)` | Write `List[Dict]` as CSV; list values are joined with `;` |

Private helpers `_normalize_user` and `_normalize_group` define the exact
field sets returned by `get_users` / `get_groups`. When changing a field,
update the corresponding `USER_FIELDS` / `GROUP_FIELDS` CSV header list and
`umapi-todb.py` table definition and insert tuple together. SQLite inserts
use explicit column lists; tuple order and placeholder count must match
those lists. `extracted_at` is SQLite-only metadata, not a normalized API field.

Exports use UTF-8. JSON preserves list values and non-ASCII characters;
CSV joins list values with `;`. Keep user group memberships as lists during
normalization and serialize them only at the output boundary.

### CLI scripts

Each script follows the same pattern: parse args → call `umapi_lib`
functions → write outputs → print output paths. API access, normalization,
and CSV/JSON serialization belong in `umapi_lib`; SQLite schema and
persistence helpers currently live in `umapi-todb.py`.

- **umapi-getusers.py** — optional `--group` and `--domain` flags filter the
  user query server-side (via `in_group`/`in_domain` kwargs to
  `UsersQuery`). Fields: `id`, `email`, `username`, `domain`, `status`,
  `type`, `firstname`, `lastname`, `country`, `businessAccount`,
  `orgSpecific`, `groups`.
- **umapi-getgroups.py** — fetches all groups/profiles. Fields: `type`,
  `groupId`, `groupName`, `memberCount`, `adminGroupName`, `productName`,
  `licenseQuota`, `singleApp`, `profileGroupName`, `userGroupName`,
  `contractName`.
- **umapi-todb.py** — fetches both users and groups and loads them into a
  SQLite database (`--db adobe.db`, default). It creates missing tables with
  `CREATE TABLE IF NOT EXISTS`, and appends each extraction with one shared
  UTC ISO 8601 `extracted_at` timestamp. Older databases gain this column;
  legacy rows keep a `NULL` timestamp. The `extractions` table records runs,
  even empty ones. Schema changes, views, and both datasets are committed
  in one transaction.
  The `groups` column on each user row is stored as a JSON string
  (`json.dumps`), queryable via SQLite's `json_each`. Accepts the same
  `--group`/`--domain` filters as `umapi-getusers.py`; these restrict only
  users, while the groups export remains unfiltered. Previous extractions
  are preserved. `product_assignments_by_domain` counts profile assignments
  per extraction/domain/product; `product_assignments_by_domain_latest`
  restricts counts to the latest run. Join memberships to groups within
  the same extraction to avoid multiplying counts across snapshots.

### Adding a new command

1. Add a `get_<entity>(conn, ...)` function and a `_normalize_<entity>`
   helper to `umapi_lib.py`.
2. Create `umapi-get<entity>.py` following the same thin CLI wrapper
   pattern (argparse → `umapi_lib` calls → print result paths).
3. Add a corresponding `pyinstaller --onefile` step for the new script in
   `.github/workflows/build.yml`.

## Configuration

`config.json` (never commit real credentials) must contain:
```json
{
  "client_id": "YOUR_OAUTH_S2S_CLIENT_ID",
  "client_secret": "YOUR_OAUTH_S2S_CLIENT_SECRET",
  "org_id": "YOUR_ORG_ID@AdobeOrg"
}
```

Local org-specific configs live in the git-ignored `test/` directory.
The release workflow bundles the root `config.json`, so keep that file as
a placeholder template.

## Releasing

`umapi_lib.__version__` is the single source of truth for the application
version. All three commands expose it through `--version`, without requiring
`--config`. Update it to match the release tag (without the `v` prefix)
before tagging.

Push a git tag to trigger the GitHub Actions build and create a release:
```bash
git tag v2.1.0
git push origin v2.1.0
```
