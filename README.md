# Umapi Command line interfaces

before starting using the CLI, create a config file based on the config.json template. Pass the config file to the CLI via the --config parameter.

## Version

All commands support `--version` without a config file:

```bash
python umapi-getusers.py --version
python umapi-getgroups.py --version
python umapi-todb.py --version
```

The version is defined once in `umapi_lib.py` as `__version__` and is
currently `2.1.0`, corresponding to release tag `v2.1.0`.
Windows releases package all three commands as standalone executables;
use the same flags, for example `umapi-todb.exe --version`.

## umapi-getusers
Exports users from the console into CSV and JSON files.

```bash
python umapi-getusers.py --config config.json --out adobe_users
```

`--config` is required. `--out` sets the output file prefix and defaults to
`adobe_users`, producing `adobe_users.csv` and `adobe_users.json`.
Use `--group` and/or `--domain` to filter users:

```bash
python umapi-getusers.py --config config.json --out filtered_users --group "Group Name" --domain example.com
```

When both filters are supplied, only users matching both are exported.
The export includes user identifiers, email, username, domain, status, identity
type, first and last names, country, business account and organization flags,
and group memberships. Memberships are stored as an array in JSON and joined
with `;` in CSV.

**Existing output files with the same prefix are overwritten.** The command
prints the exported user count and the absolute paths of both files.

## umapi-getgroups
Exports all groups and product profiles from the console into CSV and JSON files.

```bash
python umapi-getgroups.py --config config.json --out adobe_groups
```

`--config` is required. `--out` sets the output file prefix and defaults to
`adobe_groups`, producing `adobe_groups.csv` and `adobe_groups.json`.
This command exports all groups; it does not accept `--group` or `--domain`
filters.

The export includes group type, ID, name, member count, admin group name,
product name, license quota, single-app flag, profile and user group names,
and contract name. Fields absent from the API response are `null` in JSON
and empty in CSV.

**Existing output files with the same prefix are overwritten.** The command
prints the exported group count and the absolute paths of both files.

## umapi-todb
Exports users and groups from the console into the `users` and `groups` tables
of a SQLite database.

```bash
python umapi-todb.py --config config.json --db adobe.db
```

`--config` is required. `--db` defaults to `adobe.db` if omitted.
Use `--group` and/or `--domain` to filter users:

```bash
python umapi-todb.py --config config.json --db adobe.db --group "Group Name" --domain example.com
```

Filters apply only to users; all groups are always exported.
**Each run appends a new extraction without deleting previous rows.**
All users and groups from a run share an `extracted_at` timestamp stored as
UTC ISO 8601 text. The `extractions` table records each completed run,
including runs with no users or groups. Each extraction is saved in one
transaction.

Existing databases are upgraded automatically by adding `extracted_at` to
both tables. Previously exported rows are preserved with a `NULL` timestamp
because their extraction time is unknown.

The `groups` column in the `users` table stores group memberships as a JSON
array, which can be queried with SQLite's `json_each`:

```sql
SELECT u.extracted_at, u.email, membership.value AS group_name
FROM users AS u, json_each(u.groups) AS membership;
```

The `product_assignments_by_domain` view counts product profile assignments
by extraction timestamp, user domain, and product:

```sql
SELECT extracted_at, domain, productName, assignment_count
FROM product_assignments_by_domain
ORDER BY extracted_at, domain, productName;
```

For only the latest extraction, use `product_assignments_by_domain_latest`:

```sql
SELECT extracted_at, domain, productName, assignment_count
FROM product_assignments_by_domain_latest
ORDER BY domain, productName;
```

Each profile membership counts separately: a user assigned to two profiles
for the same product contributes two assignments to that product in their
domain. Memberships are matched to `groups.groupName` within the same
extraction; groups without a product name are excluded. User filters affect
only that run's counts. The historical view includes legacy rows under a
`NULL` timestamp. The latest view shows the most recent extraction, even if
it has no assignments, and shows legacy counts only until the first
timestamped extraction is saved.
