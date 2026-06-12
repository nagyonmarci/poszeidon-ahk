"""Központi konfiguráció: timeoutok, útvonalak, credentials.

A lib/Timing.ahk konstansainak utódja — de itt minden érték wait-deadline
(meddig pollozunk), nem fix sleep.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path

from .errors import ConfigError

REPO_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_EXE = r"C:\Program Files\Poszeidon\Poszeidon.exe"


@dataclass(frozen=True)
class Timeouts:
    # Timing.ahk megfeleltetés: Short/Medium -> control_ready,
    # Long/Search/Popup -> dialog_appear, Save -> save_settle,
    # Stabilize -> window_active. A Radio(1500) a verify-pollozásba olvad.
    control_ready: float = 5.0     # wait('ready'/'visible') alapértelmezés
    dialog_appear: float = 8.0     # dialógus / popup megjelenése
    save_settle: float = 10.0      # Mentés utáni verify-poll
    window_active: float = 10.0    # főablak aktiválás
    app_start: float = 60.0        # Poszeidon hidegindítás lassú
    verify_poll: float = 3.0       # Step.verify pollozási deadline
    verify_interval: float = 0.1   # pollozási lépésköz
    retry_attempts: int = 3
    retry_backoff: float = 1.5     # késleltetések: 1.0, 1.5, 2.25 s

    def scaled(self, factor: float) -> "Timeouts":
        """Minden időkorlát szorzása (terhelt szerverhez: --timeout-scale)."""
        if factor == 1.0:
            return self
        return replace(
            self,
            control_ready=self.control_ready * factor,
            dialog_appear=self.dialog_appear * factor,
            save_settle=self.save_settle * factor,
            window_active=self.window_active * factor,
            app_start=self.app_start * factor,
            verify_poll=self.verify_poll * factor,
        )


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str

    @staticmethod
    def load() -> "Credentials":
        """Sorrend: keyring ('poszeidon' service) -> POSZEIDON_PASSWORD env."""
        username = os.environ.get("POSZEIDON_USER", "").strip()
        if not username:
            raise ConfigError(
                "POSZEIDON_USER nincs beállítva (.env). "
                "Lásd: .env.example")
        password = ""
        try:
            import keyring  # csak Windowson telepített
            password = keyring.get_password("poszeidon", username) or ""
        except Exception:
            pass
        if not password:
            password = os.environ.get("POSZEIDON_PASSWORD", "").strip()
        if not password:
            raise ConfigError(
                "Nincs jelszó. Vagy keyring: "
                "python -c \"import keyring; keyring.set_password("
                "'poszeidon', 'FELHASZNALONEV', 'JELSZO')\" "
                "vagy POSZEIDON_PASSWORD a .env-ben.")
        return Credentials(username=username, password=password)


@dataclass(frozen=True)
class Config:
    exe_path: str = DEFAULT_EXE
    data_dir: Path = field(default_factory=lambda: REPO_ROOT / "data")
    log_dir: Path = field(default_factory=lambda: REPO_ROOT / "logs")
    screenshot_dir: Path = field(
        default_factory=lambda: REPO_ROOT / "logs" / "screenshots")
    journal_dir: Path = field(default_factory=lambda: REPO_ROOT / "runs")
    timeouts: Timeouts = field(default_factory=Timeouts)
    dry_run: bool = False

    @staticmethod
    def load(timeout_scale: float = 1.0, dry_run: bool = False) -> "Config":
        """Beolvassa a .env-et (ha van), és összerakja a konfigurációt."""
        try:
            from dotenv import load_dotenv
            load_dotenv(REPO_ROOT / ".env")
        except ImportError:
            pass
        exe_path = os.environ.get("POSZEIDON_EXE", DEFAULT_EXE)
        return Config(
            exe_path=exe_path,
            timeouts=Timeouts().scaled(timeout_scale),
            dry_run=dry_run,
        )
