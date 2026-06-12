"""Strukturált logolás + screenshot-mentés.

A lib/Logger.ahk utódja: fájl (DEBUG) + konzol (INFO), sor/lépés
kontextussal minden sorban.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

LOG_FORMAT = "%(asctime)s [%(levelname)-7s] [%(row)s] [%(step)s] %(message)s"
DATE_FORMAT = "%H:%M:%S"


class _ContextFilter(logging.Filter):
    """Garantálja, hogy a row/step mező mindig létezik a rekordon."""

    def filter(self, record):
        if not hasattr(record, "row"):
            record.row = "-"
        if not hasattr(record, "step"):
            record.step = "-"
        return True


def setup_logging(log_dir: Path, workflow_name: str,
                  console_level: int = logging.INFO) -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"{workflow_name}_{ts}.log"

    logger = logging.getLogger(f"poszeidon.{workflow_name}")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    logger.propagate = False

    fmt = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)
    fh.addFilter(_ContextFilter())
    logger.addHandler(fh)

    ch = logging.StreamHandler()
    ch.setLevel(console_level)
    ch.setFormatter(fmt)
    ch.addFilter(_ContextFilter())
    logger.addHandler(ch)

    logger.info("Log fájl: %s", log_file)
    return logger


class RowLogAdapter(logging.LoggerAdapter):
    """Sor- és lépés-kontextus minden logsorba (Logger.ahk Context mintája)."""

    def __init__(self, logger, row="-", step="-"):
        super().__init__(logger, {"row": row, "step": step})

    def with_step(self, step: str) -> "RowLogAdapter":
        return RowLogAdapter(self.logger, row=self.extra["row"], step=step)

    def process(self, msg, kwargs):
        extra = kwargs.setdefault("extra", {})
        extra.setdefault("row", self.extra["row"])
        extra.setdefault("step", self.extra["step"])
        return msg, kwargs


def save_screenshot(image, screenshot_dir: Path, tag: str,
                    log: logging.Logger | logging.LoggerAdapter) -> Path | None:
    """PIL-képet ment időbélyeggel. Soha nem dob kivételt — a screenshot
    diagnosztika, nem szakíthatja meg a recovery-t."""
    if image is None:
        return None
    try:
        screenshot_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = screenshot_dir / f"{ts}_{tag}.png"
        image.save(path)
        log.info("Screenshot: %s", path)
        return path
    except Exception as exc:
        log.warning("Screenshot mentése nem sikerült: %s", exc)
        return None
