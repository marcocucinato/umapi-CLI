# Umapi Command line interfaces

before starting using the CLI, create a config file based on the config.json template. Pass the config file to the CLI via the --config parameter.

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
**Each run replaces all rows in both tables**, including when user filters
are specified. Missing tables are created; existing table schemas are not migrated.

The `groups` column in the `users` table stores group memberships as a JSON
array, which can be queried with SQLite's `json_each`:

```sql
SELECT u.email, membership.value AS group_name
FROM users AS u, json_each(u.groups) AS membership;
```
