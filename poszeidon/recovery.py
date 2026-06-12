"""RecoveryManager - implements the L1-L2-L3 recovery ladder.

L1: Step retry (in steps.py)
L2: to_main_window() - popup cleanup + is_at_main polling
L3: hard_restart() - kill + start + login
"""
import time
import logging

from .app import PoszeidonApp
from .errors import RecoveryFailed, FatalError
from .log import save_screenshot


logger = logging.getLogger(__name__)


class RecoveryManager:
    def __init__(self, app: PoszeidonApp):
        self.app = app
        self.max_l2_attempts = 8

    def to_main_window(self) -> bool:
        """L2 recovery: popup cleanup with polling (no fixed 800ms sleep)."""
        logger.info("L2: Recovering to main window")
        save_screenshot("l2_before")

        for attempt in range(self.max_l2_attempts):
            if self.app.is_at_main():
                logger.info("L2 successful - at main window")
                return True

            self.app.handle_popup()
            time.sleep(0.6 + attempt * 0.2)  # increasing backoff, no fixed sleep

        logger.warning("L2 failed - escalating to L3")
        return False

    def hard_restart(self) -> bool:
        """L3: full restart + login."""
        logger.warning("L3: Hard restart")
        try:
            if self.app.restart():
                logger.info("L3 successful")
                return True
            raise RecoveryFailed("Restart failed")
        except Exception as e:
            logger.error(f"L3 failed: {e}")
            raise FatalError("Hard restart failed") from e

    def after_row_failure(self, row: int, error: Exception) -> bool:
        """Called from Workflow.run() on StepFailed."""
        logger.error(f"Row {row} failed: {error}")
        save_screenshot(f"row_{row}_failure")

        if not self.to_main_window():
            return self.hard_restart()
        return True
