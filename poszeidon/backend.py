"""Backend abstraction with lazy pywinauto import and FakeBackend for Linux tests.

Critical: pywinauto uses 0-based found_index, AHK ClassNN is 1-based.
Conversion happens ONLY in Ctl.from_classnn().
"""
import sys
from dataclasses import dataclass
from typing import Protocol, Any
import logging

logger = logging.getLogger(__name__)


class Backend(Protocol):
    """Protocol for window/control backend (real pywinauto or Fake)."""
    def connect(self, **kwargs) -> "WindowHandle": ...
    def start(self, **kwargs) -> "WindowHandle": ...


class WindowHandle(Protocol):
    """Protocol for main window."""
    def child_window(self, **kwargs) -> "ControlHandle": ...
    def set_focus(self) -> None: ...
    def exists(self, timeout: int = 0) -> bool: ...
    def is_visible(self) -> bool: ...


class ControlHandle(Protocol):
    """Protocol for individual controls."""
    def click_input(self) -> None: ...
    def type_keys(self, keys: str, with_spaces: bool = False) -> None: ...
    def wait(self, wait_for: str = "visible", timeout: int = 10) -> None: ...
    def exists(self, timeout: int = 0) -> bool: ...
    def window_text(self) -> str: ...
    def get_value(self) -> Any: ...


# Lazy import - only on Windows
_pywinauto = None


def _get_pywinauto():
    global _pywinauto
    if _pywinauto is None:
        if sys.platform != "win32":
            raise RuntimeError("pywinauto only available on Windows")
        import pywinauto
        _pywinauto = pywinauto
    return _pywinauto


class RealBackend:
    """Real pywinauto win32 backend."""
    def __init__(self):
        self.app = None

    def connect(self, path: str = None, title_re: str = None, **kwargs) -> WindowHandle:
        uia = _get_pywinauto()
        if path:
            self.app = uia.Application(backend="win32").connect(path=path, **kwargs)
        else:
            self.app = uia.Application(backend="win32").connect(title_re=title_re, **kwargs)
        return self.app.top_window()

    def start(self, exe_path: str, **kwargs) -> WindowHandle:
        uia = _get_pywinauto()
        self.app = uia.Application(backend="win32").start(exe_path, **kwargs)
        return self.app.top_window()


class FakeControl:
    """Test double for Linux CI."""
    def __init__(self, class_name: str = "", found_index: int = 0, title: str = ""):
        self.class_name = class_name
        self.found_index = found_index
        self.title = title
        self._visible = True

    def click_input(self):
        logger.debug(f"Fake click on {self.class_name}[{self.found_index}]")
    def type_keys(self, keys: str, with_spaces: bool = False):
        logger.debug(f"Fake type_keys '{keys}' on {self.class_name}")
    def wait(self, wait_for: str = "visible", timeout: int = 10):
        pass
    def exists(self, timeout: int = 0) -> bool:
        return True
    def window_text(self) -> str:
        return self.title
    def get_value(self) -> str:
        return ""


class FakeWindow:
    """Fake main window for tests."""
    def child_window(self, class_name: str = "", found_index: int = 0,
                     title: str = "", **kwargs) -> FakeControl:
        return FakeControl(class_name=class_name, found_index=found_index, title=title or "")

    def set_focus(self):
        pass
    def exists(self, timeout: int = 0) -> bool:
        return True
    def is_visible(self) -> bool:
        return True


class FakeBackend:
    """Used on Linux and in tests."""
    def connect(self, **kwargs) -> FakeWindow:
        return FakeWindow()

    def start(self, **kwargs) -> FakeWindow:
        return FakeWindow()
