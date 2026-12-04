#!/usr/bin/env python3
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
import sqlite3

import umapi_lib


def create_tables(db: sqlite3.Connection) -> None:
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id              TEXT,
            email           TEXT,
            username        TEXT,
            domain          TEXT,
            status          TEXT,
            type            TEXT,
            firstname       TEXT,
            lastname        TEXT,
            country         TEXT,
            businessAccount INTEGER,
            orgSpecific     INTEGER,
            groups          TEXT,
            extracted_at    TEXT
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            type             TEXT,
            groupId          INTEGER,
            groupName        TEXT,
            memberCount      INTEGER,
            adminGroupName   TEXT,
            productName      TEXT,
            licenseQuota     TEXT,
            singleApp        INTEGER,
            profileGroupName TEXT,
            userGroupName    TEXT,
            contractName     TEXT,
            extracted_at     TEXT
        )
    """)
    for table in ("users", "groups"):
        columns = {column[1] for column in db.execute(f"PRAGMA table_info({table})")}
        if "extracted_at" not in columns:
            db.execute(f"ALTER TABLE {table} ADD COLUMN extracted_at TEXT")
    db.execute("""
        CREATE TABLE IF NOT EXISTS extractions (
            extracted_at TEXT PRIMARY KEY NOT NULL,
            label TEXT
        )
    """)


def create_views(db: sqlite3.Connection) -> None:
    db.execute("DROP VIEW IF EXISTS product_assignments_by_domain_latest")
    db.execute("DROP VIEW IF EXISTS product_assignments_by_domain")
    db.execute("DROP VIEW IF EXISTS All_users_and_products")
    db.execute("""
        CREATE VIEW product_assignments_by_domain AS
        SELECT
            u.extracted_at,
            u.domain,
            g.productName,
            COUNT(*) AS assignment_count
        FROM users AS u
        JOIN json_each(u.groups) AS membership
        JOIN groups AS g
            ON g.groupName = membership.value
            AND g.extracted_at IS u.extracted_at
        WHERE g.productName IS NOT NULL AND g.productName <> ''
        GROUP BY u.extracted_at, u.domain, g.productName
    """)
    db.execute("""
        CREATE VIEW product_assignments_by_domain_latest AS
        SELECT extracted_at, domain, productName, assignment_count
        FROM product_assignments_by_domain
        WHERE extracted_at IS (SELECT MAX(extracted_at) FROM extractions)
    """)
    db.execute("""
        CREATE VIEW All_users_and_products AS
        SELECT *
        FROM users AS u
            JOIN
            json_each(u.groups) AS membership
            JOIN
            groups AS g
                ON g.groupName = membership.value
                AND g.extracted_at IS u.extracted_at
    """)


def insert_users(db: sqlite3.Connection, users: list, extracted_at: str) -> None:
    db.executemany(
        """
        INSERT INTO users (
            id, email, username, domain, status, type, firstname, lastname,
            country, businessAccount, orgSpecific, groups, extracted_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            (
                u["id"], u["email"], u["username"], u["domain"],
                u["status"], u["type"], u["firstname"], u["lastname"],
                u["country"], u["businessAccount"], u["orgSpecific"],
                json.dumps(u["groups"]), extracted_at,
            )
            for u in users
        ],
    )


def insert_groups(db: sqlite3.Connection, groups: list, extracted_at: str) -> None:
    db.executemany(
        """
        INSERT INTO groups (
            type, groupId, groupName, memberCount, adminGroupName, productName,
            licenseQuota, singleApp, profileGroupName, userGroupName,
            contractName, extracted_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            (
                g["type"], g["groupId"], g["groupName"], g["memberCount"],
                g["adminGroupName"], g["productName"], g["licenseQuota"],
                g["singleApp"], g["profileGroupName"], g["userGroupName"],
                g["contractName"], extracted_at,
            )
            for g in groups
        ],
    )


def main():
    parser = argparse.ArgumentParser(
        description="Export Adobe Admin Console users and groups to a SQLite database."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {umapi_lib.__version__}")
    parser.add_argument("--config", required=True, help="Path to JSON config with client_id/client_secret/org_id.")
    parser.add_argument("--db", default="adobe.db", help="SQLite database file (default: adobe.db).")
    parser.add_argument("--group", default=None, help="Filter users to members of a specific group.")
    parser.add_argument("--domain", default=None, help="Filter users to a specific domain.")
    args = parser.parse_args()

    config = umapi_lib.load_config(args.config)
    conn = umapi_lib.build_connection(config)
    extracted_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")

    print("Fetching users...")
    users = umapi_lib.get_users(conn, group=args.group, domain=args.domain)
    print(f"  {len(users)} users retrieved.")

    print("Fetching groups...")
    groups = umapi_lib.get_groups(conn)
    print(f"  {len(groups)} groups retrieved.")

    with closing(sqlite3.connect(args.db)) as db, db:
        db.execute("BEGIN")
        create_tables(db)
        create_views(db)
        db.execute("INSERT INTO extractions (extracted_at) VALUES (?)", (extracted_at,))
        insert_users(db, users, extracted_at)
        insert_groups(db, groups, extracted_at)

    print(f"Database: {os.path.abspath(args.db)}")
    print(f"Extraction: {extracted_at}")


if __name__ == "__main__":
    main()
