"""Vékony pywinauto-réteg — az EGYETLEN modul, ami pywinauto-t importál.

Két célja van:
  1. A csomag Linuxon is importálható (fejlesztés/tesztelés), mert az
     import lazy, a Win32Backend konstruktorában történik.
  2. A tesztek FakeBackenddel futnak (tests/conftest.py) ugyanezen
     Protocol-ok ellen.

Szándékosan buta: a metódusok 1:1 tükrözik a pywinauto-t, viselkedést
nem ad hozzá — a verify/retry a controls.py és steps.py dolga.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .errors import ControlNotFound


@runtime_checkable
class ControlHandle(Protocol):
    def wait(self, state: str, timeout: float) -> None: ...
    def exists(self, timeout: float = 0.5) -> bool: ...
    def click(self) -> None: ...
    def set_text(self, text: str) -> None: ...
    def get_text(self) -> str: ...
    def select(self, item: str) -> None: ...
    def is_checked(self) -> bool: ...
    def set_check(self, state: bool) -> None: ...
    def type_keys(self, keys: str) -> None: ...
    def is_visible(self) -> bool: ...


@runtime_checkable
class WindowHandle(Protocol):
    def child(self, class_name: str, found_index: int,
              title: str | None = None) -> ControlHandle: ...
    def wait(self, state: str, timeout: float) -> None: ...
    def exists(self, timeout: float = 0.5) -> bool: ...
    def class_name(self) -> str: ...
    def title(self) -> str: ...
    def is_active(self) -> bool: ...
    def set_focus(self) -> None: ...
    def close_alt_f4(self) -> None: ...
    def send_keys(self, keys: str) -> None: ...
    def capture_image(self): ...
    def children_tree(self, depth: int = 10) -> dict: ...


@runtime_checkable
class Backend(Protocol):
    def connect(self, exe: str) -> None: ...
    def start(self, exe_path: str, timeout: float) -> None: ...
    def is_running(self, exe: str) -> bool: ...
    def kill_process(self, exe: str) -> None: ...
    def main_window(self, title_re: str | None = None) -> WindowHandle: ...
    def top_windows(self) -> list[WindowHandle]: ...
    def desktop_screenshot(self): ...


# ---------------------------------------------------------------------------
# Win32 implementáció (csak Windowson példányosítható)
# ---------------------------------------------------------------------------

class Win32Control:
    def __init__(self, spec):
        self._spec = spec  # pywinauto WindowSpecification

    def wait(self, state: str, timeout: float) -> None:
        try:
            self._spec.wait(state, timeout=timeout)
        except Exception as exc:
            raise ControlNotFound(f"wait('{state}') sikertelen: {exc}") from exc

    def exists(self, timeout: float = 0.5) -> bool:
        try:
            return bool(self._spec.exists(timeout=timeout))
        except Exception:
            return False

    def click(self) -> None:
        # Üzenet-alapú click előnyben; ha a Delphi-kontroll nem reagál rá,
        # click_input() a fallback (egér-szimuláció).
        try:
            self._spec.click()
        except Exception:
            self._spec.click_input()

    def set_text(self, text: str) -> None:
        wrapper = self._spec.wrapper_object()
        try:
            wrapper.set_edit_text(text)
        except Exception:
            wrapper.set_focus()
            wrapper.type_keys("^a{BACKSPACE}", set_foreground=False)
            wrapper.type_keys(text, with_spaces=True, set_foreground=False)

    def get_text(self) -> str:
        try:
            return (self._spec.window_text() or "").strip()
        except Exception:
            return ""

    def select(self, item: str) -> None:
        self._spec.select(item)

    def is_checked(self) -> bool:
        return self._spec.get_check_state() == 1

    def set_check(self, state: bool) -> None:
        wrapper = self._spec.wrapper_object()
        if state:
            wrapper.check()
        else:
            wrapper.uncheck()

    def type_keys(self, keys: str) -> None:
        self._spec.type_keys(keys, with_spaces=True)

    def is_visible(self) -> bool:
        try:
            return bool(self._spec.is_visible())
        except Exception:
            return False


class Win32Window:
    def __init__(self, spec):
        self._spec = spec

    def child(self, class_name: str, found_index: int,
              title: str | None = None) -> Win32Control:
        kwargs = {"class_name": class_name, "found_index": found_index}
        if title is not None:
            # Cím alapú azonosítás stabilabb, ha van felirat — ilyenkor a
            # found_index a címre szűrt találatokon belül értelmetlen lenne,
            # ezért cím + osztály párost használunk index nélkül.
            kwargs = {"class_name": class_name, "title": title}
        return Win32Control(self._spec.child_window(**kwargs))

    def wait(self, state: str, timeout: float) -> None:
        try:
            self._spec.wait(state, timeout=timeout)
        except Exception as exc:
            raise ControlNotFound(f"ablak wait('{state}'): {exc}") from exc

    def exists(self, timeout: float = 0.5) -> bool:
        try:
            return bool(self._spec.exists(timeout=timeout))
        except Exception:
            return False

    def class_name(self) -> str:
        try:
            return self._spec.class_name()
        except Exception:
            return ""

    def title(self) -> str:
        try:
            return self._spec.window_text() or ""
        except Exception:
            return ""

    def is_active(self) -> bool:
        try:
            return bool(self._spec.is_active())
        except Exception:
            return False

    def set_focus(self) -> None:
        self._spec.set_focus()

    def close_alt_f4(self) -> None:
        try:
            self._spec.close()
        except Exception:
            self.send_keys("%{F4}")

    def send_keys(self, keys: str) -> None:
        self._spec.type_keys(keys, set_foreground=True)

    def capture_image(self):
        try:
            return self._spec.capture_as_image()
        except Exception:
            return None

    def children_tree(self, depth: int = 10) -> dict:
        def walk(elem, level):
            node = {
                "class_name": elem.class_name(),
                "title": (elem.window_text() or "")[:120],
                "visible": bool(elem.is_visible()),
                "rect": str(elem.rectangle()),
                "children": [],
            }
            if level < depth:
                for ch in elem.children():
                    node["children"].append(walk(ch, level + 1))
            return node

        return walk(self._spec.wrapper_object(), 0)


class Win32Backend:
    """Valódi pywinauto backend. Csak Windowson példányosítható."""

    def __init__(self):
        from pywinauto import Application  # lazy: Linuxon nincs telepítve
        self._Application = Application
        self._app = None

    def connect(self, exe: str) -> None:
        self._app = self._Application(backend="win32").connect(path=exe)

    def start(self, exe_path: str, timeout: float) -> None:
        self._app = self._Application(backend="win32").start(
            exe_path, timeout=timeout)

    def is_running(self, exe: str) -> bool:
        try:
            self._Application(backend="win32").connect(path=exe)
            return True
        except Exception:
            return False

    def kill_process(self, exe: str) -> None:
        import subprocess
        image = exe.rsplit("\\", 1)[-1]
        subprocess.run(["taskkill", "/F", "/IM", image],
                       capture_output=True, check=False)

    def _require_app(self):
        if self._app is None:
            raise ControlNotFound("Nincs élő Poszeidon-kapcsolat "
                                  "(connect/start hiányzik)")
        return self._app

    def main_window(self, title_re: str | None = None) -> Win32Window:
        app = self._require_app()
        if title_re:
            return Win32Window(app.window(title_re=title_re))
        return Win32Window(app.top_window())

    def top_windows(self) -> list[Win32Window]:
        app = self._require_app()
        return [Win32Window(w) for w in app.windows()]

    def desktop_screenshot(self):
        try:
            from PIL import ImageGrab
            return ImageGrab.grab()
        except Exception:
            return None
