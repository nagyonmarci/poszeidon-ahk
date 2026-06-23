"""Poszeidon worker agent — fő hurok.

Életciklus:
  register -> (Poszeidon felhozás) -> [poll/claim -> run -> report]* -> drain/exit

A worker egyszerre EGY taskot dolgoz fel (az AHK #SingleInstance Force, egy
desktop, egy Poszeidon ablak). Soha nem fut két AHK egyszerre egy VM-en.
"""
import datetime as dt
import logging
import time

from config import Config, AGENT_VERSION
from directus_client import DirectusClient
import excel_io
import ahk_runner
import azure_events

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("agent")


def _now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


class Agent:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.client = DirectusClient(cfg.directus_url, cfg.directus_token)
        self.wf_by_id = {}
        self.wf_by_key = {}
        self.evicting = False

    # ── Indulás ──
    def start(self):
        log.info("Worker indul: id=%s region=%s vm=%s",
                 self.cfg.worker_id, self.cfg.region, self.cfg.vm_name)
        self._load_workflow_types()
        self.client.upsert_worker(self.cfg.worker_id, {
            "azure_vm_name": self.cfg.vm_name,
            "status": "booting",
            "region": self.cfg.region,
            "vm_size": self.cfg.vm_size,
            "agent_version": AGENT_VERSION,
            "last_heartbeat_at": _now_iso(),
        })
        self._bring_up_poszeidon()
        self.client.update_worker(self.cfg.worker_id,
                                  {"status": "idle", "poszeidon_ready": True})
        self._main_loop()

    def _load_workflow_types(self):
        for wf in self.client.get_workflow_types():
            self.wf_by_id[wf["id"]] = wf
            self.wf_by_key[wf["key"]] = wf
        log.info("Betöltött workflow típusok: %s", list(self.wf_by_key))

    def _bring_up_poszeidon(self):
        """Poszeidon kliens indítása és bejelentkezés (VM-en).

        1. fázis dev gépen SKIP_POSZEIDON_BRINGUP=1 -> feltételezzük, hogy fut.
        """
        if self.cfg.skip_poszeidon_bringup or not self.cfg.poszeidon_exe:
            log.info("Poszeidon felhozás kihagyva (feltételezett: már fut).")
            return
        log.info("Poszeidon indítása: %s", self.cfg.poszeidon_exe)
        # A tényleges indítás/login a golden image startup taskja vagy egy
        # dedikált readiness AHK feladata (2. fázis); itt csak helyőrző.
        # TODO(2. fázis): pywinauto readiness check a tools/ alapján.

    # ── Fő hurok ──
    def _main_loop(self):
        last_hb = 0
        while not self.evicting:
            now = time.monotonic()
            if now - last_hb >= self.cfg.heartbeat_interval:
                last_hb = now
                self._safe_heartbeat()

            if self._check_eviction():
                self._drain()
                return

            task = self._claim_one()
            if not task:
                time.sleep(self.cfg.poll_interval)
                continue

            self._process(task)

        self._drain()

    def _safe_heartbeat(self, extra=None):
        try:
            self.client.heartbeat(self.cfg.worker_id, extra)
        except Exception as err:
            log.warning("Heartbeat hiba: %s", err)

    # ── Claim ──
    def _claim_one(self):
        try:
            candidate = self.client.find_claimable(self.cfg.supported_workflows)
        except Exception as err:
            log.warning("find_claimable hiba: %s", err)
            return None
        if not candidate:
            return None
        try:
            token = self.client.claim(candidate["id"], self.cfg.worker_id,
                                      self.cfg.lease_seconds)
        except Exception as err:
            log.warning("claim hiba (task %s): %s", candidate.get("id"), err)
            return None
        if not token:
            log.debug("Elvesztett claim verseny: task %s", candidate.get("id"))
            return None
        log.info("Task foglalva: %s", candidate["id"])
        return candidate

    # ── Feldolgozás ──
    def _process(self, task):
        task_id = task["id"]
        wf = self._resolve_workflow(task)
        if not wf:
            log.error("Ismeretlen workflow a taskon %s, failed.", task_id)
            self.client.finish_task(task_id, "failed")
            self._set_idle()
            return

        started_at = _now_iso()
        self.client.update_worker(self.cfg.worker_id,
                                  {"status": "busy", "current_task": task_id})

        attempts = (task.get("attempts") or 0) + 1
        self.client.mark_running(task_id, task.get("attempts"), self.cfg.lease_seconds)

        excel_path = self.cfg.repo_dir / wf["excel_filename"]
        try:
            excel_io.materialize_input(excel_path, task.get("payload") or {},
                                       wf.get("input_schema") or {})
        except Exception as err:
            log.error("Input Excel előállítás hiba (task %s): %s", task_id, err)
            self._report_and_finish(task, wf, attempts, started_at, excel_path,
                                    outcome="error", duration_ms=0,
                                    error_message=f"materialize: {err}")
            return

        def on_tick():
            try:
                self.client.renew_lease(task_id, self.cfg.lease_seconds)
            except Exception as err:
                log.warning("Lease renew hiba: %s", err)
            return self._check_eviction()

        timeout = wf.get("default_timeout_sec") or 300
        result = ahk_runner.run_workflow(
            self.cfg.ahk_exe, self.cfg.repo_dir, wf["ahk_entry"],
            mode="new", timeout_sec=timeout,
            on_tick=on_tick, tick_interval=self.cfg.lease_renew_interval)

        self._report_and_finish(task, wf, attempts, started_at, excel_path,
                                outcome=result.outcome,
                                duration_ms=result.duration_ms,
                                error_message=None if result.outcome == "ok"
                                else f"exit_code={result.exit_code}")

    def _report_and_finish(self, task, wf, attempts, started_at, excel_path,
                           outcome, duration_ms, error_message):
        task_id = task["id"]
        outputs = {}
        status_cell = ""
        try:
            parsed = excel_io.read_result(excel_path, wf["status_col"],
                                          wf.get("output_schema") or {})
            status_cell = parsed["status"]
            outputs = parsed["outputs"]
        except Exception as err:
            log.warning("Eredmény Excel olvasás hiba: %s", err)

        excel_file_id = self._safe_upload(excel_path)
        result_payload = {
            "task": task_id,
            "worker": self.cfg.worker_id,
            "attempt_no": attempts,
            "outcome": outcome,
            "output": {"status_cell": status_cell, **outputs},
            "excel_result_file": excel_file_id,
            "started_at": started_at,
            "finished_at": _now_iso(),
            "duration_ms": duration_ms,
            "error_message": error_message,
        }
        try:
            self.client.create_result(result_payload)
        except Exception as err:
            log.warning("Result létrehozás hiba: %s", err)

        # Task végállapot / újrasorolás.
        max_attempts = task.get("max_attempts") or 3
        if outcome == "ok":
            self.client.finish_task(task_id, "done")
            log.info("Task kész: %s", task_id)
        elif outcome == "evicted":
            self.client.requeue_task(task_id)  # azonnal újra
            log.info("Task evicted, újrasorolva: %s", task_id)
        elif attempts >= max_attempts:
            self.client.finish_task(task_id, "dead")
            log.warning("Task dead (kimerült próbák): %s", task_id)
        else:
            backoff = min(300, 30 * attempts)
            self.client.requeue_task(task_id, backoff_seconds=backoff)
            log.info("Task újrasorolva %ss múlva: %s", backoff, task_id)

        self._set_idle()

    def _safe_upload(self, path):
        try:
            if path.exists():
                return self.client.upload_file(path)
        except Exception as err:
            log.warning("Fájl feltöltés hiba (%s): %s", path, err)
        return None

    def _set_idle(self):
        try:
            self.client.update_worker(self.cfg.worker_id,
                                      {"status": "idle", "current_task": None})
        except Exception as err:
            log.warning("Worker idle frissítés hiba: %s", err)

    def _resolve_workflow(self, task):
        wt = task.get("workflow_type")
        if isinstance(wt, dict):
            # find_claimable fields=*,workflow_type.* miatt beágyazott lehet
            return self.wf_by_id.get(wt.get("id")) or wt
        return self.wf_by_id.get(wt)

    # ── Eviction ──
    def _check_eviction(self):
        events = azure_events.poll_events(self.cfg.vm_name)
        if not events:
            return False
        self.evicting = True
        for ev in events:
            log.warning("Spot eviction esemény: %s", ev.get("EventType"))
            azure_events.ack_event(ev.get("EventId"))
        return True

    def _drain(self):
        log.info("Worker leállás (drain).")
        try:
            status = "evicted" if self.evicting else "terminated"
            self.client.update_worker(self.cfg.worker_id, {"status": status})
        except Exception as err:
            log.warning("Drain státusz hiba: %s", err)


def main():
    cfg = Config()
    if not cfg.directus_token:
        raise SystemExit("DIRECTUS_TOKEN nincs beállítva.")
    Agent(cfg).start()


if __name__ == "__main__":
    main()
