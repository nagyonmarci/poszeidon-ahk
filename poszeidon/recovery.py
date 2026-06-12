"""Recovery-létra.

L1 — Step-retry: a Step.run()-ban él (steps.py), nem itt.
L2 — to_main_window(): dialógus-takarítás ablak-enumerációval
     (a RecoverToMainWindow ESC-spam okosabb portja).
L3 — hard_restart(): kill + start + login.
L4 — resume: ingyen van — a checkpoint lemezen, a CLI újrafuttatása
     pontosan onnan folytat.

Triggerelés: a Workflow.run() soronként hívja az after_row_failure()-t.
"""

from __future__ import annotations

from .app import PoszeidonApp
from .config import Config
from .controlmap import MSG_FORM
from .controls import _poll
from .errors import FatalError, RecoveryFailed


class RecoveryManager:
    MAX_CLEANUP_ROUNDS = 8  # az AHK maxEscPresses öröksége

    def __init__(self, app: PoszeidonApp, config: Config, log):
        self.app = app
        self.config = config
        self.log = log

    def to_main_window(self) -> bool:
        """L2: minden dialógus bezárása a főablakig. True = sikerült."""
        log = self.log
        for round_no in range(1, self.MAX_CLEANUP_ROUNDS + 1):
            if self.app.is_at_main():
                break
            dialogs = self.app.list_dialogs_above_main()
            if not dialogs:
                break
            log.info("recovery L2 (%d. kör): %d dialógus",
                     round_no, len(dialogs))
            for dlg in dialogs:
                try:
                    if dlg.class_name() == MSG_FORM:
                        dlg.send_keys("{ENTER}")
                    else:
                        dlg.send_keys("{ESC}")
                        if dlg.exists(timeout=0.5):
                            dlg.close_alt_f4()
                except Exception as exc:
                    log.debug("dialógus-zárás hiba: %s", exc)
            # Nem fix sleep: pollozzuk, beállt-e a főablak.
            t = self.config.timeouts
            _poll(self.app.is_at_main, timeout=t.verify_poll,
                  interval=t.verify_interval)
        try:
            self.app.activate_main()
        except Exception as exc:
            log.warning("főablak-aktiválás hiba: %s", exc)
        ok = self.app.is_at_main()
        log.info("recovery L2 eredmény: %s", "OK" if ok else "SIKERTELEN")
        return ok

    def hard_restart(self) -> None:
        """L3: kill + start + login. Login-hiba esetén FatalError."""
        self.log.warning("recovery L3: hard restart")
        self.app.screenshot("before_restart")
        self.app.kill()
        try:
            self.app.start()
            self.app.login()
        except Exception as exc:
            raise FatalError(
                f"Restart + login sikertelen, a futás nem folytatható: {exc}"
            ) from exc
        self.log.info("recovery L3 kész: app újraindítva, bejelentkezve")

    def after_row_failure(self, navigate=None) -> None:
        """Sor-hiba után: L2, ha az nem megy, L3 (+ opcionális
        visszanavigálás a workflow képernyőjére)."""
        if self.to_main_window():
            return
        self.hard_restart()
        if navigate is not None:
            try:
                navigate()
            except Exception as exc:
                raise RecoveryFailed(
                    f"Restart utáni visszanavigálás sikertelen: {exc}") from exc
        else:
            self.log.warning(
                "Restart után a(z) megfelelő képernyőre kézzel kell "
                "visszanavigálni, mielőtt a futást újraindítod!")
