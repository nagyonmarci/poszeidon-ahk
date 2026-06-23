#!/usr/bin/env python3
"""Létrehozza a legkisebb jogú "worker" Directus role-t és a hozzá tartozó
permissionöket (2. fázis: per-worker token + worker role).

A worker jogai:
  - workflow_types : olvasás
  - tasks          : olvasás + frissítés (claim/lease/státusz)
  - workers        : létrehozás + frissítés (saját regisztráció/heartbeat)
  - results        : létrehozás
  - directus_files : létrehozás (Excel/log feltöltés)

Használat:
    DIRECTUS_URL=... DIRECTUS_TOKEN=<admin> python bootstrap_roles.py
A kiírt role id-t add meg az orchestratornak DIRECTUS_WORKER_ROLE_ID néven.

Megjegyzés a "csak saját task" szűrésről: a tasks.assigned_worker a worker GUID-ját
tárolja, ami független a Directus user id-tól. A szigorú "worker csak a saját
taskját mozgathatja" szűréshez a worker Directus user id-ját kell az
assigned_worker-höz kötni — ez egy finomítás, lásd a kód végi TODO-t.
"""
import os
import sys

import requests

BASE = os.environ.get("DIRECTUS_URL", "http://localhost:8055").rstrip("/")
TOKEN = os.environ.get("DIRECTUS_TOKEN", "")
session = requests.Session()
session.headers["Authorization"] = f"Bearer {TOKEN}"


def api(method, path, **kw):
    r = session.request(method, f"{BASE}{path}", **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text}")
    return r.json().get("data") if r.text else None


def ensure_role():
    roles = api("GET", "/roles?filter[name][_eq]=worker") or []
    if roles:
        print(f"= worker role már létezik: {roles[0]['id']}")
        return roles[0]["id"]
    role = api("POST", "/roles", json={
        "name": "worker",
        "admin_access": False,
        "app_access": False,
        "icon": "smart_toy",
        "description": "Poszeidon worker agent (legkisebb jog).",
    })
    print(f"+ worker role: {role['id']}")
    return role["id"]


def ensure_permission(role_id, collection, action, fields="*"):
    existing = api("GET",
                   f"/permissions?filter[role][_eq]={role_id}"
                   f"&filter[collection][_eq]={collection}"
                   f"&filter[action][_eq]={action}") or []
    if existing:
        return
    api("POST", "/permissions", json={
        "role": role_id, "collection": collection, "action": action,
        "fields": fields, "permissions": {}, "validation": {},
    })
    print(f"+ permission: {collection}.{action}")


def main():
    if not TOKEN:
        sys.exit("DIRECTUS_TOKEN (admin) nincs beállítva.")
    role_id = ensure_role()
    ensure_permission(role_id, "workflow_types", "read")
    ensure_permission(role_id, "tasks", "read")
    ensure_permission(role_id, "tasks", "update")
    ensure_permission(role_id, "workers", "create")
    ensure_permission(role_id, "workers", "update")
    ensure_permission(role_id, "workers", "read")
    ensure_permission(role_id, "results", "create")
    ensure_permission(role_id, "directus_files", "create")
    print(f"\nKész. DIRECTUS_WORKER_ROLE_ID={role_id}")
    # TODO (finomítás): a tasks.update permissionhöz "permissions" szűrő, ami az
    # assigned_worker == saját identitás feltételt ellenőrzi, miután a worker
    # Directus user id-t kötöttük az assigned_worker mezőhöz.


if __name__ == "__main__":
    main()
