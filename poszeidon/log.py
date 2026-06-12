"""Logging setup with row/step context and screenshot support."""
import logging
from pathlib import Path
from datetime import datetime
from PIL import ImageGrab
import os


def setup_logging(log_dir: str = "logs") -> None:
    """Setup logging to file and console with RowLogAdapter support."""
    log_dir_path = Path(log_dir)
    log_dir_path.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir_path / f"poszeidon_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


class RowLogAdapter(logging.LoggerAdapter):
    """Adds row and step context to log messages."""
    def process(self, msg, kwargs):
        extra = self.extra or {}
        row = extra.get("row", "-")
        step = extra.get("step", "-")
        prefix = f"[Row {row} | Step {step}]"
        return f"{prefix} {msg}", kwargs


def save_screenshot(name: str, screenshot_dir: str = "screenshots") -> Path:
    """Save screenshot for debugging/recovery."""
    dir_path = Path(screenshot_dir)
    dir_path.mkdir(exist_ok=True)
    path = dir_path / f"{name}_{datetime.now().strftime('%H%M%S')}.png"
    try:
        img = ImageGrab.grab()
        img.save(path)
        logging.getLogger(__name__).info(f"Screenshot saved: {path}")
        return path
    except Exception:
        logging.getLogger(__name__).warning("Failed to take screenshot")
        return Path(path)
