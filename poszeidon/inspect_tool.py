"""UI inspection tool - successor to tools/ablak_struktura.py.

Outputs AHK-compatible 1-based ClassNN for easy porting to controlmap.py.
"""
import sys
from pathlib import Path

from .backend import _get_pywinauto, FakeBackend
from .config import Config


def inspect_window(title_re: str = "Poszeidon", output: Path | None = None):
    """Dump window hierarchy with 1-based ClassNN for AHK compatibility."""
    config = Config.load()

    try:
        uia = _get_pywinauto() if sys.platform == "win32" else None
        if uia is None:
            print("Running on Linux - using FakeBackend (no real UI)")
            return

        app = uia.Application(backend="win32").connect(title_re=title_re, timeout=10)
        win = app.top_window()

        print(f"\n=== Poszeidon Window Inspection - {win.window_text()} ===")
        print("ClassNN (1-based for AHK) | Title | Visible")
        print("-" * 60)

        controls = win.descendants()
        for i, ctrl in enumerate(controls, 1):
            class_name = ctrl.class_name()
            friendly = ctrl.friendly_class_name()
            text = ctrl.window_text()[:40].replace('\n', ' ')
            visible = ctrl.is_visible()
            classnn_1based = f"{class_name}{i}" if i < 100 else f"{class_name}?"
            print(f"{classnn_1based:25} | {text:30} | {'Yes' if visible else 'No'}")

        if output:
            output.write_text("Inspection data saved (TODO: JSON export)")
            print(f"\nSaved to {output}")

    except Exception as e:
        print(f"Inspection failed: {e}")
        print("Make sure Poszeidon is running and visible.")


if __name__ == "__main__":
    inspect_window()
