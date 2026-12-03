#!/usr/bin/env python3
import argparse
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
            groups          TEXT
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
            contractName     TEXT
        )
    """)
    db.commit()


def insert_users(db: sqlite3.Connection, users: list) -> None:
    db.execute("DELETE FROM users")
    db.executemany(
        "INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (
                u["id"], u["email"], u["username"], u["domain"],
                u["status"], u["type"], u["firstname"], u["lastname"],
                u["country"], u["businessAccount"], u["orgSpecific"],
                json.dumps(u["groups"]),
            )
            for u in users
        ],
    )
    db.commit()


def insert_groups(db: sqlite3.Connection, groups: list) -> None:
    db.execute("DELETE FROM groups")
    db.executemany(
        "INSERT INTO groups VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [
            (
                g["type"], g["groupId"], g["groupName"], g["memberCount"],
                g["adminGroupName"], g["productName"], g["licenseQuota"],
                g["singleApp"], g["profileGroupName"], g["userGroupName"],
                g["contractName"],
            )
            for g in groups
        ],
    )
    db.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Export Adobe Admin Console users and groups to a SQLite database."
    )
    parser.add_argument("--config", required=True, help="Path to JSON config with client_id/client_secret/org_id.")
    parser.add_argument("--db", default="adobe.db", help="SQLite database file (default: adobe.db).")
    parser.add_argument("--group", default=None, help="Filter users to members of a specific group.")
    parser.add_argument("--domain", default=None, help="Filter users to a specific domain.")
    args = parser.parse_args()

    config = umapi_lib.load_config(args.config)
    conn = umapi_lib.build_connection(config)

    print("Fetching users...")
    users = umapi_lib.get_users(conn, group=args.group, domain=args.domain)
    print(f"  {len(users)} users retrieved.")

    print("Fetching groups...")
    groups = umapi_lib.get_groups(conn)
    print(f"  {len(groups)} groups retrieved.")

    db = sqlite3.connect(args.db)
    create_tables(db)
    insert_users(db, users)
    insert_groups(db, groups)
    db.close()

    print(f"Database: {os.path.abspath(args.db)}")


if __name__ == "__main__":
    main()
