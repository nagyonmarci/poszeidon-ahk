"""Minimális Directus REST kliens az orchestratorhoz (queue mélység, workerek)."""
import datetime as dt
import os

import requests

BASE = os.environ["DIRECTUS_URL"].rstrip("/")
TOKEN = os.environ["DIRECTUS_ADMIN_TOKEN"]
_session = requests.Session()
_session.headers["Authorization"] = f"Bearer {TOKEN}"


def _now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _get(path):
    r = _session.get(f"{BASE}{path}", timeout=30)
    r.raise_for_status()
    return r.json().get("data")


def _patch(path, body):
    r = _session.patch(f"{BASE}{path}", json=body, timeout=30)
    r.raise_for_status()
    return r.json().get("data") if r.text else None


def _post(path, body):
    r = _session.post(f"{BASE}{path}", json=body, timeout=30)
    r.raise_for_status()
    return r.json().get("data") if r.text else None


def pending_count():
    now = _now_iso()
    rows = _get(f"/items/tasks?filter[status][_eq]=pending"
                f"&filter[_or][0][available_at][_null]=true"
                f"&filter[_or][1][available_at][_lte]={now}"
                f"&aggregate[count]=id")
    return int(rows[0]["count"]["id"]) if rows else 0


def workers_by_status():
    rows = _get("/items/workers?groupBy[]=status&aggregate[count]=id") or []
    return {r["status"]: int(r["count"]["id"]) for r in rows}


def live_workers():
    return _get("/items/workers?filter[status][_nin]=terminated,evicted&limit=-1") or []


def stale_running_tasks():
    now = _now_iso()
    return _get(f"/items/tasks?filter[status][_in]=assigned,running"
                f"&filter[lease_expires_at][_lt]={now}&limit=-1") or []


def requeue_or_kill(task):
    attempts = task.get("attempts") or 0
    max_attempts = task.get("max_attempts") or 3
    if attempts >= max_attempts:
        _patch(f"/items/tasks/{task['id']}", {"status": "dead", "lease_expires_at": None})
        return "dead"
    _patch(f"/items/tasks/{task['id']}", {
        "status": "pending", "assigned_worker": None, "claim_token": None,
        "lease_expires_at": None, "available_at": _now_iso(),
    })
    return "requeued"


def mark_worker(worker_id, status):
    _patch(f"/items/workers/{worker_id}", {"status": status})
