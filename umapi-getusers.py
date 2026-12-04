#!/usr/bin/env python3
import argparse
import os

import umapi_lib

USER_FIELDS = [
    "id", "email", "username", "domain", "status", "type",
    "firstname", "lastname", "country", "businessAccount", "orgSpecific", "groups",
]


def main():
    parser = argparse.ArgumentParser(description="Export Adobe Admin Console users.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {umapi_lib.__version__}")
    parser.add_argument("--config", required=True, help="Path to JSON config with client_id/client_secret/org_id.")
    parser.add_argument("--out", default="adobe_users", help="Output file prefix (default: adobe_users).")
    parser.add_argument("--group", default=None, help="Filter users to members of a specific group.")
    parser.add_argument("--domain", default=None, help="Filter users to a specific domain.")
    args = parser.parse_args()

    config = umapi_lib.load_config(args.config)
    conn = umapi_lib.build_connection(config)
    exported = umapi_lib.get_users(conn, group=args.group, domain=args.domain)

    json_path = f"{args.out}.json"
    csv_path = f"{args.out}.csv"
    umapi_lib.write_json(exported, json_path)
    umapi_lib.write_csv(exported, USER_FIELDS, csv_path)

    print(f"Exported {len(exported)} users.")
    print(f"JSON: {os.path.abspath(json_path)}")
    print(f"CSV : {os.path.abspath(csv_path)}")


if __name__ == "__main__":
    main()
