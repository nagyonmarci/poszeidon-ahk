#!/usr/bin/env python3
"""Directus séma + seed bootstrap a poszeidon-ahk elosztott rendszerhez.

Idempotens: létrehozza a workflow_types / tasks / workers / results kollekciókat,
a köztük lévő m2o relációkat, majd beolvassa a workflow_types seedet.

Használat:
    pip install requests
    export DIRECTUS_URL=http://localhost:8055
    export DIRECTUS_TOKEN=<admin static token vagy admin login token>
    python bootstrap_schema.py

Admin token készítése a Directus UI-ban: User Directory → admin user → Token →
Generate, majd Save. Vagy login: POST /auth/login → access_token.
"""
import json
import os
import sys
from pathlib import Path

import requests

DIRECTUS_URL = os.environ.get("DIRECTUS_URL", "http://localhost:8055").rstrip("/")
DIRECTUS_TOKEN = os.environ.get("DIRECTUS_TOKEN", "")
SEED_FILE = Path(__file__).parent / "seed" / "workflow_types.json"

session = requests.Session()
if DIRECTUS_TOKEN:
    session.headers["Authorization"] = f"Bearer {DIRECTUS_TOKEN}"


def api(method, path, **kwargs):
    url = f"{DIRECTUS_URL}{path}"
    resp = session.request(method, url, **kwargs)
    if resp.status_code >= 400:
        raise RuntimeError(f"{method} {path} -> {resp.status_code}: {resp.text}")
    if resp.text:
        return resp.json().get("data")
    return None


def collection_exists(name):
    try:
        api("GET", f"/collections/{name}")
        return True
    except RuntimeError:
        return False


def create_collection(name, meta, fields):
    if collection_exists(name):
        print(f"  = kollekció már létezik: {name}")
        return
    api("POST", "/collections", json={"collection": name, "meta": meta,
                                      "schema": {}, "fields": fields})
    print(f"  + kollekció létrehozva: {name}")


def ensure_relation(collection, field, related_collection):
    """m2o reláció létrehozása, ha még nincs."""
    existing = api("GET", "/relations") or []
    for r in existing:
        if r.get("collection") == collection and r.get("field") == field:
            return
    api("POST", "/relations", json={
        "collection": collection,
        "field": field,
        "related_collection": related_collection,
    })
    print(f"  + reláció: {collection}.{field} -> {related_collection}")


# ── Meződefiníció-segédek ───────────────────────────────────────────────

def pk_auto():
    return {"field": "id", "type": "integer",
            "meta": {"hidden": True, "interface": "input", "readonly": True},
            "schema": {"is_primary_key": True, "has_auto_increment": True}}


def pk_uuid():
    return {"field": "id", "type": "uuid",
            "meta": {"hidden": True, "interface": "input", "readonly": True,
                     "special": ["uuid"]},
            "schema": {"is_primary_key": True}}


def field(name, ftype, **schema):
    meta = {"interface": "input"}
    if "choices" in schema:
        meta = {"interface": "select-dropdown",
                "options": {"choices": [{"text": c, "value": c}
                                        for c in schema.pop("choices")]}}
    if ftype == "json":
        meta = {"interface": "input-code", "options": {"language": "json"}, "special": ["cast-json"]}
    if ftype in ("dateTime",):
        meta = {"interface": "datetime"}
    return {"field": name, "type": ftype, "meta": meta, "schema": schema}


def m2o_field(name, related):
    return {"field": name, "type": "integer",
            "meta": {"interface": "select-dropdown-m2o", "special": ["m2o"]},
            "schema": {}}


def m2o_uuid_field(name):
    return {"field": name, "type": "uuid",
            "meta": {"interface": "select-dropdown-m2o", "special": ["m2o"]},
            "schema": {}}


def timestamps():
    return [
        {"field": "date_created", "type": "timestamp",
         "meta": {"interface": "datetime", "readonly": True, "hidden": True,
                  "special": ["date-created"]}, "schema": {}},
        {"field": "date_updated", "type": "timestamp",
         "meta": {"interface": "datetime", "readonly": True, "hidden": True,
                  "special": ["date-updated"]}, "schema": {}},
    ]


def main():
    if not DIRECTUS_TOKEN:
        sys.exit("DIRECTUS_TOKEN nincs beállítva.")

    print("Séma létrehozása...")

    # workflow_types — workflow katalógus
    create_collection("workflow_types",
        {"icon": "category", "note": "AHK workflow katalógus (data-driven)"},
        [pk_auto(),
         field("key", "string", is_unique=True),
         field("ahk_entry", "string"),
         field("excel_filename", "string"),  # cél Excel relatív útvonala (GetConfig().ExcelFile)
         field("excel_template", "uuid"),  # opcionális Directus file id (üres sablon)
         field("status_col", "string"),
         field("input_schema", "json"),
         field("output_schema", "json"),
         field("default_timeout_sec", "integer", default_value=300),
         field("max_retries", "integer", default_value=2),
         *timestamps()])

    # workers — VM regiszter (GUID PK)
    create_collection("workers",
        {"icon": "dns", "note": "Worker VM regiszter"},
        [pk_uuid(),
         field("azure_vm_name", "string"),
         field("azure_resource_id", "string"),
         field("status", "string", choices=["provisioning", "booting", "idle",
                                             "busy", "draining", "evicted", "terminated"],
               default_value="booting"),
         field("last_heartbeat_at", "timestamp"),
         m2o_field("current_task", "tasks"),
         field("poszeidon_ready", "boolean", default_value=False),
         field("region", "string"),
         field("vm_size", "string"),
         field("private_ip", "string"),
         field("agent_version", "string"),
         *timestamps()])

    # tasks — sor szintű queue
    create_collection("tasks",
        {"icon": "task", "note": "Sor szintű feladat queue"},
        [pk_auto(),
         m2o_field("workflow_type", "workflow_types"),
         field("payload", "json"),
         field("status", "string", choices=["pending", "assigned", "running",
                                             "done", "failed", "dead", "cancelled"],
               default_value="pending"),
         field("priority", "integer", default_value=0),
         m2o_uuid_field("assigned_worker"),
         field("claim_token", "uuid"),
         field("lease_expires_at", "timestamp"),
         field("attempts", "integer", default_value=0),
         field("max_attempts", "integer", default_value=3),
         field("available_at", "timestamp"),
         *timestamps()])

    # results — append-only eredmények
    create_collection("results",
        {"icon": "fact_check", "note": "Feladat eredmények (próbánként egy sor)"},
        [pk_auto(),
         m2o_field("task", "tasks"),
         m2o_uuid_field("worker"),
         field("attempt_no", "integer", default_value=1),
         field("outcome", "string", choices=["ok", "error", "timeout", "evicted", "crashed"]),
         field("output", "json"),
         field("excel_result_file", "uuid"),
         field("log_file", "uuid"),
         field("started_at", "timestamp"),
         field("finished_at", "timestamp"),
         field("duration_ms", "integer"),
         field("error_message", "text"),
         *timestamps()])

    print("Relációk létrehozása...")
    ensure_relation("workers", "current_task", "tasks")
    ensure_relation("tasks", "workflow_type", "workflow_types")
    ensure_relation("tasks", "assigned_worker", "workers")
    ensure_relation("results", "task", "tasks")
    ensure_relation("results", "worker", "workers")

    seed_workflow_types()
    print("Kész.")


def seed_workflow_types():
    if not SEED_FILE.exists():
        print(f"  ! seed fájl hiányzik: {SEED_FILE}")
        return
    rows = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    existing = {r["key"] for r in (api("GET", "/items/workflow_types?limit=-1") or [])}
    for row in rows:
        if row["key"] in existing:
            print(f"  = workflow_type már létezik: {row['key']}")
            continue
        api("POST", "/items/workflow_types", json=row)
        print(f"  + workflow_type: {row['key']}")


if __name__ == "__main__":
    main()
