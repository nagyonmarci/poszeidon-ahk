"""PoszeidonApp - main application controller.

Handles connect/start/restart, login, popup management, is_at_main(), screenshot.
"""
from pathlib import Path
import time
import logging

from .backend import RealBackend, FakeBackend
from .config import Config
from .log import save_screenshot
from .controlmap import SCREENS
from .errors import RecoveryFailed, FatalError


logger = logging.getLogger(__name__)


class PoszeidonApp:
    def __init__(self, config: Config):
        self.config = config
        self.backend = RealBackend() if hasattr(config, '_is_windows') else FakeBackend()
        self.main_window = None
        self.current_screen = None
        self.logger = logger

    def connect(self, title_re: str = "Poszeidon") -> bool:
        """Connect to running Poszeidon instance."""
        try:
            self.main_window = self.backend.connect(title_re=title_re, timeout=10)
            self.main_window.set_focus()
            logger.info("Connected to running Poszeidon")
            return True
        except Exception as e:
            logger.warning(f"Connect failed: {e}")
            return False

    def start(self) -> bool:
        """Start Poszeidon if not running."""
        if not self.config.credentials.exe_path:
            logger.error("POSZEIDON_EXE not configured")
            return False
        try:
            self.main_window = self.backend.start(self.config.credentials.exe_path)
            logger.info("Started Poszeidon")
            time.sleep(5)  # initial load
            return True
        except Exception as e:
            logger.error(f"Start failed: {e}")
            return False

    def restart(self) -> bool:
        """Hard restart + login (L3 recovery)."""
        logger.info("Hard restart initiated")
        save_screenshot("before_restart")
        self.kill()
        if not self.start():
            raise FatalError("Failed to restart Poszeidon")
        return self.login()

    def kill(self):
        """Kill Poszeidon process."""
        import psutil
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and 'Poszeidon' in proc.info['name']:
                proc.kill()
                time.sleep(2)

    def login(self) -> bool:
        """Run LoginWorkflow (placeholder for now)."""
        logger.info("Login sequence started (using placeholder controls)")
        # Will be replaced by real LoginWorkflow in Phase 5
        from .workflows.login import LoginWorkflow
        try:
            wf = LoginWorkflow(self)
            wf.run()
            logger.info("Login successful")
            return True
        except Exception as e:
            logger.error(f"Login failed: {e}")
            raise FatalError("Login failed") from e

    def is_at_main(self) -> bool:
        """Poll-based main window check (no fixed sleep)."""
        if not self.main_window:
            return False
        try:
            return self.main_window.exists(timeout=1) and self.main_window.is_visible()
        except:
            return False

    def handle_popup(self) -> bool:
        """L2: clean up TMessageForm, #32770, TfrxPreviewForm etc. (ported from AHK)."""
        logger.debug("Popup handling (ESC + focus recovery)")
        try:
            if self.main_window:
                self.main_window.type_keys("{ESC 3}")
                self.main_window.set_focus()
            return True
        except Exception as e:
            logger.warning(f"Popup handling failed: {e}")
            return False

    def screenshot(self, name: str = "state") -> Path:
        return save_screenshot(name)
