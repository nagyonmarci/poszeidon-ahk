"""Teszt-infrastruktúra: FakeBackend a backend.py Protocol-jai ellen.

A tesztek Linuxon (pywinauto nélkül) futnak — a Win32Backend helyett a
FakeBackend szolgálja ki a PoszeidonApp-ot.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from poszeidon.config import Config, Timeouts
from poszeidon.errors import ControlNotFound
from poszeidon.log import RowLogAdapter


# ---------------------------------------------------------------------------
# Fake kontroll / ablak / backend
# ---------------------------------------------------------------------------

class FakeControl:
    def __init__(self, class_name: str, title: str = "", text: str = "",
                 visible: bool = True, present: bool = True,
                 checked: bool = False, stubborn: bool = False,
                 select_raises: bool = False, on_click=None):
        self.class_name = class_name
        self.title = title
        self.text = text
        self.visible = visible
        self.present = present
        self.checked = checked
        self.stubborn = stubborn          # set_text nem írja át a szöveget
        self.select_raises = select_raises
        self.on_click = on_click
        self.clicks = 0
        self.typed: list[str] = []

    # Protocol-metódusok
    def wait(self, state: str, timeout: float) -> None:
        if not self.present:
            raise ControlNotFound(f"{self.class_name}: nem létezik")
        if state == "visible" and not self.visible:
            raise ControlNotFound(f"{self.class_name}: nem látható")

    def exists(self, timeout: float = 0.5) -> bool:
        return self.present

    def click(self) -> None:
        self.clicks += 1
        if self.on_click is not None:
            self.on_click(self)

    def set_text(self, text: str) -> None:
        if not self.stubborn:
            self.text = text

    def get_text(self) -> str:
        return self.text

    def select(self, item: str) -> None:
        if self.select_raises:
            raise RuntimeError("select nem támogatott")
        self.text = item

    def is_checked(self) -> bool:
        return self.checked

    def set_check(self, state: bool) -> None:
        self.checked = state

    def type_keys(self, keys: str) -> None:
        self.typed.append(keys)
        # combo type_keys-fallback szimulálása: "érték{ENTER}" -> érték
        if keys.endswith("{ENTER}") and len(keys) > len("{ENTER}"):
            self.text = keys[:-len("{ENTER}")]

    def is_visible(self) -> bool:
        return self.visible and self.present


class FakeWindow:
    def __init__(self, class_name: str = "TMainForm", title: str = "Poszeidon",
                 controls: list[FakeControl] | None = None,
                 close_on_keys: bool = False):
        self._class_name = class_name
        self._title = title
        self.controls = controls or []
        self.present = True
        self.active = True
        self.sent_keys: list[str] = []
        self.close_on_keys = close_on_keys  # popup: billentyűre eltűnik

    def add(self, ctl: FakeControl) -> FakeControl:
        self.controls.append(ctl)
        return ctl

    # Protocol-metódusok
    def child(self, class_name: str, found_index: int,
              title: str | None = None) -> FakeControl:
        if title is not None:
            for c in self.controls:
                if c.class_name == class_name and c.title == title:
                    return c
            return FakeControl(class_name, title=title, present=False)
        matches = [c for c in self.controls if c.class_name == class_name]
        if found_index < len(matches):
            return matches[found_index]
        return FakeControl(class_name, present=False)

    def wait(self, state: str, timeout: float) -> None:
        if not self.present:
            raise ControlNotFound(f"ablak ({self._class_name}) nem létezik")

    def exists(self, timeout: float = 0.5) -> bool:
        return self.present

    def class_name(self) -> str:
        return self._class_name

    def title(self) -> str:
        return self._title

    def is_active(self) -> bool:
        return self.active and self.present

    def set_focus(self) -> None:
        self.active = True

    def close_alt_f4(self) -> None:
        self.present = False

    def send_keys(self, keys: str) -> None:
        self.sent_keys.append(keys)
        if self.close_on_keys:
            self.present = False

    def capture_image(self):
        return None

    def children_tree(self, depth: int = 10) -> dict:
        return {
            "class_name": self._class_name,
            "title": self._title,
            "visible": True,
            "rect": "(0, 0, 100, 100)",
            "children": [{
                "class_name": c.class_name,
                "title": c.title,
                "visible": c.visible,
                "rect": "(0, 0, 10, 10)",
                "children": [],
            } for c in self.controls],
        }


class FakeBackend:
    def __init__(self, main: FakeWindow | None = None):
        self.main = main or FakeWindow()
        self.windows: list[FakeWindow] = [self.main]
        self.running = True
        self.kills = 0
        self.starts = 0
        self.connects = 0

    def add_window(self, window: FakeWindow) -> FakeWindow:
        self.windows.append(window)
        return window

    # Protocol-metódusok
    def connect(self, exe: str) -> None:
        if not self.running:
            raise ControlNotFound("nem fut")
        self.connects += 1

    def start(self, exe_path: str, timeout: float) -> None:
        self.starts += 1
        self.running = True
        self.main.present = True

    def is_running(self, exe: str) -> bool:
        return self.running

    def kill_process(self, exe: str) -> None:
        self.kills += 1
        self.running = False

    def main_window(self, title_re: str | None = None) -> FakeWindow:
        return self.main

    def top_windows(self) -> list[FakeWindow]:
        return [w for w in self.windows if w.present]

    def desktop_screenshot(self):
        return None


# ---------------------------------------------------------------------------
# Fixture-ök
# ---------------------------------------------------------------------------

FAST_TIMEOUTS = Timeouts(
    control_ready=0.2, dialog_appear=0.3, save_settle=0.3,
    window_active=0.2, app_start=0.5, verify_poll=0.1,
    verify_interval=0.01, retry_attempts=3, retry_backoff=1.5)


@pytest.fixture(autouse=True)
def no_retry_sleep(monkeypatch):
    """A retry-backoff alvását kiiktatjuk, hogy a tesztek gyorsak legyenek."""
    import poszeidon.steps as steps_mod
    monkeypatch.setattr(steps_mod.time, "sleep", lambda s: None)


@pytest.fixture
def test_config(tmp_path) -> Config:
    return Config(
        exe_path="Poszeidon.exe",
        data_dir=tmp_path / "data",
        log_dir=tmp_path / "logs",
        screenshot_dir=tmp_path / "logs" / "screenshots",
        journal_dir=tmp_path / "runs",
        timeouts=FAST_TIMEOUTS)


@pytest.fixture
def logger() -> logging.Logger:
    lg = logging.getLogger("test")
    lg.setLevel(logging.DEBUG)
    lg.handlers = [logging.NullHandler()]
    return lg


@pytest.fixture
def row_log(logger):
    return RowLogAdapter(logger, row="sor2")


@pytest.fixture
def fake_backend() -> FakeBackend:
    return FakeBackend()


@pytest.fixture
def app(fake_backend, test_config, logger):
    from poszeidon.app import PoszeidonApp
    a = PoszeidonApp(fake_backend, test_config, logger)
    a.connect()
    return a


def make_xlsx(path: Path, headers: list[str], rows: list[list]) -> Path:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
