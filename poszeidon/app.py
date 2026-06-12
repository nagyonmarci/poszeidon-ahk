"""PoszeidonApp: session-kezelés, ablak-hozzáférés, popupok, login.

A lib/PoszeidonWindow.ahk utódja — plusz az app-életciklus
(start/restart/login), ami az AHK-ban nem volt automatizálva.
"""

from __future__ import annotations

import time
from pathlib import Path

from .backend import Backend, WindowHandle
from .config import Config, Credentials
from .controlmap import MAIN_TITLE_RE, MSG_FORM, Screen
from .controls import BoundControl, Ctl, _poll, wrapper_for
from .errors import ControlNotFound, FatalError
from .log import save_screenshot


class PoszeidonApp:
    """A pywinauto-session és a főablak tulajdonosa."""

    def __init__(self, backend: Backend, config: Config, log):
        self.backend = backend
        self.config = config
        self.log = log
        self._main: WindowHandle | None = None

    # ── Session-életciklus ──

    def connect(self) -> None:
        self.backend.connect(self.config.exe_path)
        self._main = self.backend.main_window(title_re=MAIN_TITLE_RE)
        self._main.wait("ready", timeout=self.config.timeouts.window_active)
        self.log.info("Csatlakozva a futó Poszeidonhoz")

    def start(self) -> None:
        self.log.info("Poszeidon indítása: %s", self.config.exe_path)
        self.backend.start(self.config.exe_path,
                           timeout=self.config.timeouts.app_start)
        # A főablak (vagy a login-ablak) megjelenésére várunk.
        deadline = time.monotonic() + self.config.timeouts.app_start
        last_exc: Exception | None = None
        while time.monotonic() < deadline:
            try:
                self._main = self.backend.main_window(title_re=MAIN_TITLE_RE)
                self._main.wait("exists", timeout=2.0)
                return
            except Exception as exc:
                last_exc = exc
                time.sleep(1.0)
        raise FatalError(f"A Poszeidon nem indult el időben: {last_exc}")

    def ensure_session(self) -> None:
        """Csatlakozás futó apphoz; ha nem fut, indítás + login."""
        try:
            self.connect()
        except Exception:
            self.log.info("Nem fut a Poszeidon — indítás + bejelentkezés")
            self.start()
            self.login()

    def restart(self) -> None:
        self.kill()
        self.start()
        self.login()

    def kill(self) -> None:
        self.log.warning("Poszeidon.exe kilövése")
        self.backend.kill_process(self.config.exe_path)
        self._main = None
        # Megvárjuk, míg tényleg leáll.
        _poll(lambda: not self.backend.is_running(self.config.exe_path),
              timeout=15.0, interval=0.5)

    def login(self) -> None:
        """A login-workflow futtatása (workflows/login.py).
        A kontroll-térkép kitöltéséig PLACEHOLDER — lásd controlmap.LOGIN."""
        from .workflows.login import run_login
        run_login(self, self.config, self.log)

    # ── Ablak-hozzáférés ──

    @property
    def main_window(self) -> WindowHandle:
        if self._main is None:
            raise ControlNotFound("Nincs főablak — ensure_session() hiányzik?")
        return self._main

    def bind(self, ctl: Ctl, window: WindowHandle | None = None,
             kind: type[BoundControl] | None = None) -> BoundControl:
        cls = kind or wrapper_for(ctl)
        return cls(ctl, window or self.main_window,
                   self.config.timeouts, self.log)

    def control(self, screen: Screen, name: str,
                kind: type[BoundControl] | None = None) -> BoundControl:
        return self.bind(screen.get(name), kind=kind)

    def send_keys(self, keys: str) -> None:
        self.main_window.send_keys(keys)

    # ── Dialógus-tudatosság (PoszeidonWindow popup-logika portja) ──

    def window_by_class(self, class_name: str) -> WindowHandle | None:
        try:
            for w in self.backend.top_windows():
                if w.class_name() == class_name and w.exists(timeout=0.2):
                    return w
        except Exception:
            pass
        return None

    def wait_window_class(self, class_name: str,
                          timeout: float) -> WindowHandle:
        result: list[WindowHandle] = []

        def found():
            w = self.window_by_class(class_name)
            if w is not None:
                result.append(w)
                return True
            return False

        if not _poll(found, timeout, 0.2):
            raise ControlNotFound(
                f"Ablak nem jelent meg: {class_name} ({timeout}s)")
        return result[0]

    def wait_window_title_re(self, title_re: str,
                             timeout: float) -> WindowHandle:
        import re as _re
        pat = _re.compile(title_re)
        result: list[WindowHandle] = []

        def found():
            try:
                for w in self.backend.top_windows():
                    if pat.search(w.title() or "") and w.exists(timeout=0.2):
                        result.append(w)
                        return True
            except Exception:
                pass
            return False

        if not _poll(found, timeout, 0.2):
            raise ControlNotFound(
                f"Ablak nem jelent meg: title~{title_re!r} ({timeout}s)")
        return result[0]

    def active_popup(self) -> WindowHandle | None:
        return self.window_by_class(MSG_FORM)

    def dismiss_popup(self, key: str = "{ENTER}",
                      timeout: float = 2.0) -> bool:
        """Legfelső TMessageForm lenyomása. True, ha volt mit lezárni."""
        popup = self.active_popup()
        if popup is None:
            # rövid türelmi idő: a popup épp most jelenhet meg
            try:
                popup = self.wait_window_class(MSG_FORM, timeout=timeout)
            except ControlNotFound:
                return False
        try:
            popup.set_focus()
        except Exception:
            pass
        popup.send_keys(key)
        _poll(lambda: self.window_by_class(MSG_FORM) is None,
              timeout=self.config.timeouts.dialog_appear, interval=0.2)
        return True

    def list_dialogs_above_main(self) -> list[WindowHandle]:
        """A főablakon kívüli, látható top-level ablakok (recovery-hez)."""
        dialogs = []
        main_class = ""
        try:
            main_class = self.main_window.class_name()
        except Exception:
            pass
        try:
            for w in self.backend.top_windows():
                if not w.exists(timeout=0.2):
                    continue
                if main_class and w.class_name() == main_class:
                    continue
                dialogs.append(w)
        except Exception:
            pass
        return dialogs

    def close_dialogs_above_main(self) -> int:
        """A főablak feletti összes dialógus bezárása (Alt+F4 / close).
        Az AHK vak 'Send !{F4}' mintájának célzott utódja."""
        dialogs = self.list_dialogs_above_main()
        for dlg in dialogs:
            try:
                if dlg.class_name() == MSG_FORM:
                    dlg.send_keys("{ENTER}")
                else:
                    dlg.close_alt_f4()
            except Exception as exc:
                self.log.debug("dialógus-zárás hiba: %s", exc)
        return len(dialogs)

    def is_at_main(self) -> bool:
        try:
            return (self.main_window.exists(timeout=0.5)
                    and self.active_popup() is None
                    and not self.list_dialogs_above_main())
        except Exception:
            return False

    def activate_main(self) -> None:
        self.main_window.set_focus()
        self.main_window.wait("ready",
                              timeout=self.config.timeouts.window_active)

    # ── Diagnosztika ──

    def screenshot(self, tag: str) -> Path | None:
        image = None
        try:
            image = self.main_window.capture_image()
        except Exception:
            pass
        if image is None:
            image = self.backend.desktop_screenshot()
        return save_screenshot(image, self.config.screenshot_dir, tag, self.log)
