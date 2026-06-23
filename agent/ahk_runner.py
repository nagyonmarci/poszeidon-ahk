"""AHK workflow futtatása és felügyelete a worker agentből.

Az AHK belépési pont (run_*.ahk) felügyelet nélküli módban fut:
    AutoHotkey.exe run_<entry>.ahk /unattended /mode=new
Kilépési kódok (lib/BaseFSM.ahk):
    0 = minden sor OK
    2 = kész, de volt sor-hiba
    3 = végzetes/setup hiba (nincs input, Poszeidon nem aktiválható)
"""
import subprocess
import sys
import time

# Kilépési kód -> (outcome, sikeres-e)
EXIT_OK = 0
EXIT_ROW_ERRORS = 2
EXIT_FATAL = 3

OUTCOME_BY_CODE = {
    EXIT_OK: "ok",
    EXIT_ROW_ERRORS: "error",
    EXIT_FATAL: "crashed",
}


class AhkResult:
    def __init__(self, outcome, exit_code, duration_ms, timed_out=False):
        self.outcome = outcome
        self.exit_code = exit_code
        self.duration_ms = duration_ms
        self.timed_out = timed_out


def _taskkill(image):
    """Beragadt folyamat lelövése (csak Windowson)."""
    if not sys.platform.startswith("win"):
        return
    subprocess.run(["taskkill", "/F", "/IM", image, "/T"],
                   capture_output=True, check=False)


def run_workflow(ahk_exe, repo_dir, ahk_entry, mode="new", timeout_sec=300,
                 on_tick=None, tick_interval=15):
    """Lefuttatja a megadott run_*.ahk-t és megvárja a kilépést.

    on_tick: opcionális callback, amit ~tick_interval mp-enként hívunk futás közben
             (lease-renew, eviction-ellenőrzés). Ha az on_tick True-t ad vissza,
             megszakítjuk a futást (pl. spot eviction) -> outcome "evicted".

    Visszaad: AhkResult.
    """
    cmd = [str(ahk_exe), ahk_entry, "/unattended", f"/mode={mode}"]
    start = time.monotonic()
    try:
        proc = subprocess.Popen(cmd, cwd=str(repo_dir))
    except FileNotFoundError as err:
        raise RuntimeError(f"AutoHotkey nem található: {ahk_exe} ({err})")

    last_tick = start
    while True:
        exit_code = proc.poll()
        if exit_code is not None:
            duration = int((time.monotonic() - start) * 1000)
            return AhkResult(OUTCOME_BY_CODE.get(exit_code, "crashed"), exit_code, duration)

        now = time.monotonic()
        if now - start > timeout_sec:
            proc.kill()
            _taskkill("AutoHotkey.exe")
            _taskkill("excel.exe")
            return AhkResult("timeout", None, int((now - start) * 1000), timed_out=True)

        if on_tick and now - last_tick >= tick_interval:
            last_tick = now
            if on_tick():  # True -> megszakítás (eviction)
                proc.kill()
                _taskkill("AutoHotkey.exe")
                _taskkill("excel.exe")
                return AhkResult("evicted", None, int((now - start) * 1000))

        time.sleep(1)
