#!/usr/bin/env python3
import csv
import json
from typing import Dict, List, Optional

from umapi_client import Connection, GroupsQuery, OAuthS2S, UsersQuery  # v3 API

__version__ = "2.1.0"


def load_config(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_connection(config: Dict) -> Connection:
    oauth = OAuthS2S(
        client_id=config["client_id"],
        client_secret=config["client_secret"],
    )
    return Connection(org_id=config["org_id"], auth=oauth)


def get_users(
    conn: Connection,
    group: Optional[str] = None,
    domain: Optional[str] = None,
) -> List[Dict]:
    kwargs = {}
    if group:
        kwargs["in_group"] = group
    if domain:
        kwargs["in_domain"] = domain
    return [_normalize_user(u) for u in UsersQuery(conn, **kwargs)]


def get_groups(conn: Connection) -> List[Dict]:
    return [_normalize_group(g) for g in GroupsQuery(conn)]


def write_json(data: List[Dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def write_csv(data: List[Dict], fieldnames: List[str], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in data:
            w.writerow({k: ";".join(v) if isinstance(v, list) else v for k, v in row.items()})


def _normalize_user(u: Dict) -> Dict:
    return {
        "id": u.get("id"),
        "email": u.get("email"),
        "username": u.get("username"),
        "domain": u.get("domain"),
        "status": u.get("status"),
        "type": u.get("type"),
        "firstname": u.get("firstname"),
        "lastname": u.get("lastname"),
        "country": u.get("country"),
        "businessAccount": u.get("businessAccount"),
        "orgSpecific": u.get("orgSpecific"),
        "groups": u.get("groups", []),
    }


def _normalize_group(g: Dict) -> Dict:
    return {
        "type": g.get("type"),
        "groupId": g.get("groupId"),
        "groupName": g.get("groupName"),
        "memberCount": g.get("memberCount"),
        "adminGroupName": g.get("adminGroupName"),
        "productName": g.get("productName"),
        "licenseQuota": g.get("licenseQuota"),
        "singleApp": g.get("singleApp"),
        "profileGroupName": g.get("profileGroupName"),
        "userGroupName": g.get("userGroupName"),
        "contractName": g.get("contractName"),
    }
