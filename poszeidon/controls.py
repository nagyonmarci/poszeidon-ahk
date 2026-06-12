"""Kontroll-címzés és típusos, verifikáló wrapperek.

KRITIKUS: az AHK ClassNN (pl. "TSDABitBtn37") 1-alapú, a pywinauto
found_index 0-alapú. A konverzió kizárólag itt, a Ctl.from_classnn()-ben
történik — máshol soha ne számolj indexet kézzel.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

from .backend import ControlHandle, WindowHandle
from .config import Timeouts
from .errors import ConfigError, ControlNotFound, VerificationFailed

_CLASSNN_RE = re.compile(r"^([A-Za-z_#][A-Za-z_0-9#]*?)(\d+)$")


@dataclass(frozen=True)
class Ctl:
    class_name: str
    index: int                 # 0-alapú pywinauto found_index
    title: str | None = None   # opcionális felirat-fallback ("Mentés", "...")

    @staticmethod
    def from_classnn(classnn: str, title: str | None = None) -> "Ctl":
        """AHK ClassNN -> Ctl. Pl. "TSDABitBtn35" -> Ctl("TSDABitBtn", 34)."""
        m = _CLASSNN_RE.match(classnn)
        if not m:
            raise ConfigError(f"Érvénytelen ClassNN: {classnn!r}")
        class_name, nn = m.group(1), int(m.group(2))
        if nn < 1:
            raise ConfigError(f"A ClassNN 1-alapú, kaptam: {classnn!r}")
        return Ctl(class_name=class_name, index=nn - 1, title=title)

    def classnn(self) -> str:
        """Vissza AHK-stílusú (1-alapú) ClassNN-né, loghoz/diagnosztikához."""
        return f"{self.class_name}{self.index + 1}"


def _poll(predicate, timeout: float, interval: float = 0.1) -> bool:
    """Pollozó várakozás — a keretrendszer wait-primitívje fix sleep helyett."""
    deadline = time.monotonic() + timeout
    while True:
        if predicate():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)


class BoundControl:
    """Egy Ctl élő ablakhoz kötve; minden művelet wait('ready')-vel kezd."""

    def __init__(self, ctl: Ctl, window: WindowHandle,
                 timeouts: Timeouts, log):
        self.ctl = ctl
        self.window = window
        self.timeouts = timeouts
        self.log = log

    def _resolve(self) -> ControlHandle:
        return self.window.child(self.ctl.class_name, self.ctl.index,
                                 title=self.ctl.title)

    def handle(self, state: str = "ready",
               timeout: float | None = None) -> ControlHandle:
        h = self._resolve()
        t = timeout if timeout is not None else self.timeouts.control_ready
        try:
            h.wait(state, timeout=t)
        except ControlNotFound:
            raise ControlNotFound(
                f"Kontroll nem érhető el: {self.ctl.classnn()}"
                + (f" ('{self.ctl.title}')" if self.ctl.title else "")
                + f" [{state}, {t}s]")
        return h

    def exists(self, timeout: float = 0.5) -> bool:
        return self._resolve().exists(timeout=timeout)

    def is_visible(self) -> bool:
        try:
            return self._resolve().is_visible()
        except Exception:
            return False

    def wait_visible(self, timeout: float | None = None) -> None:
        self.handle("visible", timeout)

    def get_text(self) -> str:
        return self.handle().get_text()


class Button(BoundControl):
    def click(self) -> None:
        # Itt nincs verifikáció: a klikk kimenetele (dialógus nyílt,
        # mező változott) kontextusfüggő — a Step-szintű verify dolga.
        self.handle().click()


class Edit(BoundControl):
    def set_text(self, value: str) -> None:
        h = self.handle()
        h.set_text(value)
        # Beépített verify: visszaolvasás. A Delphi lassan repaintel,
        # ezért pollozva.
        if not _poll(lambda: h.get_text() == value,
                     self.timeouts.verify_poll,
                     self.timeouts.verify_interval):
            actual = h.get_text()
            raise VerificationFailed(
                f"{self.ctl.classnn()}: beírt érték nem egyezik "
                f"(várt: {value!r}, kapott: {actual!r})")

    def send_keys(self, keys: str) -> None:
        self.handle().type_keys(keys)


class Memo(Edit):
    """TSDAMemo — viselkedésében Edit."""


class Combo(BoundControl):
    def choose(self, value: str) -> None:
        h = self.handle()
        try:
            h.select(value)
        except Exception:
            # Bevált fallback (tools/erkeztetes2.py): begépelés + Enter.
            h.type_keys(f"{value}{{ENTER}}")
        if not _poll(lambda: h.get_text().startswith(value),
                     self.timeouts.verify_poll,
                     self.timeouts.verify_interval):
            actual = h.get_text()
            raise VerificationFailed(
                f"{self.ctl.classnn()}: combo-kiválasztás nem egyezik "
                f"(várt: {value!r}, kapott: {actual!r})")


class Radio(BoundControl):
    def select(self) -> None:
        h = self.handle()
        if h.is_checked():
            return  # idempotens: már ki van választva
        h.click()
        if not _poll(h.is_checked,
                     self.timeouts.verify_poll,
                     self.timeouts.verify_interval):
            raise VerificationFailed(
                f"{self.ctl.classnn()}: rádiógomb nem váltott át")


class Checkbox(BoundControl):
    def set(self, state: bool = True) -> None:
        h = self.handle()
        if h.is_checked() == state:
            return  # idempotens: nem kattintunk feleslegesen
        h.set_check(state)
        if not _poll(lambda: h.is_checked() == state,
                     self.timeouts.verify_poll,
                     self.timeouts.verify_interval):
            raise VerificationFailed(
                f"{self.ctl.classnn()}: checkbox nem vette fel a(z) "
                f"{state} állapotot")


# Delphi osztálynév-prefix -> wrapper típus
WRAPPER_BY_PREFIX: list[tuple[str, type[BoundControl]]] = [
    ("TSDARadioButton", Radio),
    ("TSDACheckbox", Checkbox),
    ("TSDAComboBox", Combo),
    ("TSDAMemo", Memo),
    ("TSDAEdit", Edit),
    ("TSDABitBtn", Button),
    ("Edit", Edit),       # natív Windows Edit (pl. Mentés másként dialógus)
    ("Button", Button),
]


def wrapper_for(ctl: Ctl) -> type[BoundControl]:
    for prefix, cls in WRAPPER_BY_PREFIX:
        if ctl.class_name.startswith(prefix):
            return cls
    return BoundControl
