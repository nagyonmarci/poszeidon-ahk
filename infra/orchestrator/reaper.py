"""Lease reaper + stale-worker reaper.

Lease reaper: a lejárt lease-ű assigned/running taskokat visszateszi pending-re
(ha maradt próba) vagy dead-re. Ez teszi a spot-evictiont öngyógyítóvá, mert az
evictált VM abbahagyja a lease-renew-t.

Stale-worker reaper: a régóta heartbeat nélküli workereket evicted-re állítja és
törli a VM-et.
"""
import datetime as dt
import os

import directus
import vm
import tokens

STALE_WORKER_SECONDS = int(os.environ.get("STALE_WORKER_SECONDS", "180"))


def reap_leases():
    requeued, dead = 0, 0
    for task in directus.stale_running_tasks():
        if directus.requeue_or_kill(task) == "dead":
            dead += 1
        else:
            requeued += 1
    return {"requeued": requeued, "dead": dead}


def reap_stale_workers():
    now = dt.datetime.now(dt.timezone.utc)
    reaped = []
    for w in directus.live_workers():
        hb = w.get("last_heartbeat_at")
        if not hb:
            continue
        last = dt.datetime.fromisoformat(hb.replace("Z", "+00:00"))
        if (now - last).total_seconds() > STALE_WORKER_SECONDS:
            directus.mark_worker(w["id"], "evicted")
            if w.get("azure_vm_name"):
                vm.delete_vm(w["azure_vm_name"])
                tokens.revoke_worker_token(w["azure_vm_name"])
            reaped.append(w.get("azure_vm_name") or w["id"])
    return {"reaped": reaped}
