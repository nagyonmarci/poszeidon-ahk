"""Directus REST kliens a worker agenthez.

A kulcs művelet az atomi task-foglalás (claim) optimista compare-and-swap-pel:
a Directus nem ad SKIP LOCKED-et REST-en, ezért a PATCH-et a `status=pending`
őrrel feltételhez kötjük; ha 0 sort érint, a worker elvesztette a versenyt.
"""
import datetime as dt
import uuid

import requests


def _now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _future_iso(seconds):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=seconds)).isoformat()


class DirectusClient:
    def __init__(self, base_url, token, timeout=30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"

    def _req(self, method, path, **kwargs):
        kwargs.setdefault("timeout", self.timeout)
        resp = self.session.request(method, f"{self.base_url}{path}", **kwargs)
        if resp.status_code >= 400:
            raise RuntimeError(f"{method} {path} -> {resp.status_code}: {resp.text}")
        return resp.json().get("data") if resp.text else None

    # ── workflow_types ──
    def get_workflow_types(self):
        return self._req("GET", "/items/workflow_types?limit=-1") or []

    # ── workers ──
    def upsert_worker(self, worker_id, patch):
        """Létrehozza vagy frissíti a worker rekordot (GUID PK)."""
        try:
            self._req("GET", f"/items/workers/{worker_id}")
            return self._req("PATCH", f"/items/workers/{worker_id}", json=patch)
        except RuntimeError:
            body = dict(patch)
            body["id"] = worker_id
            return self._req("POST", "/items/workers", json=body)

    def update_worker(self, worker_id, patch):
        return self._req("PATCH", f"/items/workers/{worker_id}", json=patch)

    def heartbeat(self, worker_id, extra=None):
        patch = {"last_heartbeat_at": _now_iso()}
        if extra:
            patch.update(extra)
        return self.update_worker(worker_id, patch)

    # ── tasks ──
    def find_claimable(self, supported_keys):
        """Egy jelölt pending task lekérése (legmagasabb prioritás, legrégebbi)."""
        now = _now_iso()
        params = [
            "filter[status][_eq]=pending",
            f"filter[_or][0][available_at][_null]=true",
            f"filter[_or][1][available_at][_lte]={now}",
            "sort=-priority,date_created",
            "limit=1",
            "fields=*,workflow_type.*",
        ]
        if supported_keys:
            keys = ",".join(supported_keys)
            params.append(f"filter[workflow_type][key][_in]={keys}")
        rows = self._req("GET", "/items/tasks?" + "&".join(params)) or []
        return rows[0] if rows else None

    def claim(self, task_id, worker_id, lease_seconds):
        """Atomi foglalás: csak ha még pending. Visszaad: claim_token vagy None."""
        token = str(uuid.uuid4())
        patch = {
            "status": "assigned",
            "assigned_worker": worker_id,
            "claim_token": token,
            "lease_expires_at": _future_iso(lease_seconds),
        }
        # Az őr: csak pending sort érint. Directus a query-filtert is alkalmazza PATCH-nél.
        result = self._req(
            "PATCH",
            f"/items/tasks/{task_id}?filter[status][_eq]=pending&fields=id,claim_token,assigned_worker,attempts",
            json=patch,
        )
        # Megerősítés: tényleg mi nyertük-e (verseny esetén más is PATCH-elhetett).
        confirm = self._req("GET", f"/items/tasks/{task_id}?fields=claim_token,assigned_worker,status")
        if confirm and confirm.get("claim_token") == token \
                and str(confirm.get("assigned_worker")) == str(worker_id):
            return token
        return None

    def mark_running(self, task_id, attempts, lease_seconds):
        """assigned -> running, az attempts számláló növelésével."""
        return self._req("PATCH", f"/items/tasks/{task_id}", json={
            "status": "running",
            "attempts": (attempts or 0) + 1,
            "lease_expires_at": _future_iso(lease_seconds),
        })

    def renew_lease(self, task_id, lease_seconds):
        return self._req("PATCH", f"/items/tasks/{task_id}",
                         json={"lease_expires_at": _future_iso(lease_seconds)})

    def finish_task(self, task_id, status):
        return self._req("PATCH", f"/items/tasks/{task_id}",
                         json={"status": status, "lease_expires_at": None})

    def requeue_task(self, task_id, backoff_seconds=0):
        return self._req("PATCH", f"/items/tasks/{task_id}", json={
            "status": "pending",
            "assigned_worker": None,
            "claim_token": None,
            "lease_expires_at": None,
            "available_at": _future_iso(backoff_seconds) if backoff_seconds else _now_iso(),
        })

    def create_task(self, workflow_type_id, payload, priority=0, max_attempts=3):
        return self._req("POST", "/items/tasks", json={
            "workflow_type": workflow_type_id,
            "payload": payload,
            "status": "pending",
            "priority": priority,
            "attempts": 0,
            "max_attempts": max_attempts,
        })

    # ── results ──
    def create_result(self, payload):
        return self._req("POST", "/items/results", json=payload)

    def upload_file(self, path, title=None):
        with open(path, "rb") as fh:
            files = {"file": (title or path.split("/")[-1], fh)}
            resp = self.session.post(f"{self.base_url}/files", files=files, timeout=self.timeout)
        if resp.status_code >= 400:
            raise RuntimeError(f"file upload -> {resp.status_code}: {resp.text}")
        return resp.json()["data"]["id"]
