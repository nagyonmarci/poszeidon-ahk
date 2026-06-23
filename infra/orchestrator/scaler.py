"""Reconcile-to-desired-state skálázó.

A pending taskok és az idle/foglalt workerek alapján kiszámolja a kívánt
worker-számot, és felskáláz (új spot VM) a cap-ig, cooldownnal.
Leskálázás: az idle worker N perc után magától leáll (agent), vagy ha pending==0,
az orchestrator reapeli az idle-eket.
"""
import os

import directus
import tokens
import vm

MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "5"))
TASKS_PER_WORKER = int(os.environ.get("TASKS_PER_WORKER", "1"))
DIRECTUS_URL = os.environ["DIRECTUS_URL"]
KEY_VAULT_URL = os.environ["KEY_VAULT_URL"]
REGION = os.environ.get("AZURE_LOCATION", "westeurope")
ADMIN_PASSWORD = os.environ["AZURE_ADMIN_PASSWORD"]


def reconcile():
    pending = directus.pending_count()
    counts = directus.workers_by_status()
    active = sum(counts.get(s, 0) for s in
                 ("provisioning", "booting", "idle", "busy", "draining"))
    idle = counts.get("idle", 0)

    desired = min(MAX_WORKERS, -(-pending // TASKS_PER_WORKER))  # ceil
    to_add = max(0, desired - active)

    created = []
    for _ in range(to_add):
        name = vm._new_name()
        secret = tokens.mint_worker_token(name)
        info = vm.create_spot_vm(DIRECTUS_URL, secret, KEY_VAULT_URL, REGION,
                                 ADMIN_PASSWORD)
        created.append(info["vm_name"])

    return {
        "pending": pending, "active_workers": active, "idle": idle,
        "desired": desired, "created": created,
    }


def scale_down_idle():
    """Ha nincs pending task, az idle workereket leállítjuk."""
    if directus.pending_count() > 0:
        return {"removed": []}
    removed = []
    for w in directus.live_workers():
        if w.get("status") == "idle":
            directus.mark_worker(w["id"], "terminated")
            if w.get("azure_vm_name"):
                vm.delete_vm(w["azure_vm_name"])
                tokens.revoke_worker_token(w["azure_vm_name"])
            removed.append(w.get("azure_vm_name"))
    return {"removed": removed}
