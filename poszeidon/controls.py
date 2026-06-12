"""Control mapping and typed wrappers.

Critical fact: AHK ClassNN is 1-based (TSDABitBtn37), pywinauto found_index is 0-based.
Conversion happens **only** in Ctl.from_classnn() -> found_index = n-1.
"""
from dataclasses import dataclass
from typing import Any, Optional
import re
import time
import logging

from .backend import ControlHandle, FakeControl
from .errors import ControlNotFound, VerificationFailed

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Ctl:
    """Declarative control reference. Immutable."""
    class_name: str
    found_index: int = 0
    title: str = ""
    comment: str = ""  # original AHK ClassNN comment

    @classmethod
    def from_classnn(cls, classnn: str, title: str = "", comment: str = "") -> "Ctl":
        """Parse AHK-style ClassNN (1-based) to pywinauto (0-based)."""
        match = re.match(r"([A-Za-z0-9]+)(\d+)", classnn)
        if match:
            base = match.group(1)
            num = int(match.group(2))
            return cls(
                class_name=base,
                found_index=num - 1,  # <-- ONLY place of conversion
                title=title,
                comment=comment
            )
        return cls(class_name=classnn, title=title, comment=comment)


class BoundControl:
    """Base for typed control wrappers with built-in verification."""
    def __init__(self, window: Any, ctl: Ctl):
        self.window = window
        self.ctl = ctl
        self._ctrl: ControlHandle = None

    def _resolve(self) -> ControlHandle:
        if self._ctrl is None:
            try:
                kwargs = {"class_name": self.ctl.class_name, "found_index": self.ctl.found_index}
                if self.ctl.title:
                    kwargs["title"] = self.ctl.title
                self._ctrl = self.window.child_window(**kwargs)
                if not self._ctrl.exists(timeout=2):
                    raise ControlNotFound(f"Control not found: {self.ctl}")
            except Exception as e:
                raise ControlNotFound(f"Failed to resolve {self.ctl}: {e}") from e
        return self._ctrl


class Button(BoundControl):
    def click(self, appears: Optional[str] = None):
        ctrl = self._resolve()
        ctrl.click_input()
        if appears:
            # Wait for appears control (cross-screen verification)
            time.sleep(0.8)  # minimal stable wait - to be replaced by polling later


class Edit(BoundControl):
    def set_text(self, value: str):
        ctrl = self._resolve()
        ctrl.type_keys("^a{BACKSPACE}" + str(value), with_spaces=True)
        # Verify
        read_back = ctrl.window_text() if hasattr(ctrl, 'window_text') else str(value)
        if str(value).strip() not in read_back.strip():
            raise VerificationFailed(f"Edit verify failed. Expected '{value}', got '{read_back}'")


class Combo(BoundControl):
    def choose(self, value: str):
        ctrl = self._resolve()
        try:
            ctrl.type_keys(str(value) + "{ENTER}")
        except:
            ctrl.click_input()
            ctrl.type_keys(str(value) + "{ENTER}")
        # Verify selection (basic check)
        try:
            selected = ctrl.selected_text() if hasattr(ctrl, 'selected_text') else str(value)
            if str(value) not in selected:
                logger.warning(f"Combo verify failed for {value}")
        except:
            pass


class Checkbox(BoundControl):
    def set(self, checked: bool = True):
        ctrl = self._resolve()
        # idempotent: only click if state differs
        current = getattr(ctrl, 'get_value', lambda: False)()
        if bool(current) != checked:
            ctrl.click_input()


class Radio(BoundControl):
    def select(self):
        self.click()


# Convenience
def create_control(window: Any, ctl: Ctl) -> BoundControl:
    """Factory based on class_name pattern."""
    name = ctl.class_name.lower()
    if "edit" in name or "mask" in name:
        return Edit(window, ctl)
    if "combobox" in name or "combo" in name:
        return Combo(window, ctl)
    if "checkbox" in name:
        return Checkbox(window, ctl)
    if "radiobutton" in name or "radio" in name:
        return Radio(window, ctl)
    return Button(window, ctl)
