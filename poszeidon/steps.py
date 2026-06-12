"""Step definition and verify-retry-recover motor.

No fixed sleep except exponential backoff in retries.
Every action wrapped in verify + optional appears_ctl check.
"""
import time
from dataclasses import dataclass
from typing import Callable, Any, Optional
import logging

from .errors import StepFailed, VerificationFailed
from .log import RowLogAdapter, save_screenshot


logger = logging.getLogger(__name__)


@dataclass
class Step:
    name: str
    action: Callable
    verify: Optional[Callable] = None
    when: Optional[Callable] = None
    retries: int = 3
    backoff: float = 1.5
    on_retry: Optional[Callable] = None
    critical: bool = True
    appears_ctl: Optional[tuple] = None  # (screen, control_name)


class StepList(list):
    """Mutable list of Steps with fluent editing for variants."""
    def replace(self, old_name: str, new_step: Step) -> "StepList":
        for i, s in enumerate(self):
            if s.name == old_name:
                self[i] = new_step
                return self
        raise KeyError(f"Step {old_name} not found. Valid: {[s.name for s in self]}")

    def remove(self, *names: str) -> "StepList":
        self[:] = [s for s in self if s.name not in names]
        return self

    def insert_after(self, after_name: str, new_step: Step) -> "StepList":
        for i, s in enumerate(self):
            if s.name == after_name:
                self.insert(i + 1, new_step)
                return self
        raise KeyError(f"Anchor step {after_name} not found")


def run_step(step: Step, ctx: Any, row_logger: RowLogAdapter) -> None:
    """Template method: verify-retry-recover cycle."""
    if step.when and not step.when(ctx):
        row_logger.info(f"Skipped conditional step: {step.name}")
        return

    last_err = None
    for attempt in range(1, step.retries + 1):
        try:
            row_logger.info(f"{step.name} (attempt {attempt})")

            # Action
            step.action(ctx)

            # Verification (polling)
            if step.verify:
                _poll_verify(step.verify, ctx, timeout=3.0)

            # Appears check (cross-control verification)
            if step.appears_ctl:
                screen, ctl_name = step.appears_ctl
                from .controlmap import SCREENS
                if screen in SCREENS and ctl_name in SCREENS[screen]:
                    # Poll for appears control (replaces AHK WaitForVisible)
                    ctl = SCREENS[screen][ctl_name]
                    ctrl = create_control(ctx.app.main_window, ctl)
                    _poll_verify(lambda c: ctrl._resolve().exists(timeout=0.5), ctx, timeout=4.0)

            row_logger.info(f"✓ {step.name}")
            return

        except Exception as e:
            last_err = e
            save_screenshot(f"{ctx.row}_{step.name}_a{attempt}")

            if step.on_retry:
                try:
                    step.on_retry(ctx)
                except Exception as retry_err:
                    logger.warning(f"on_retry failed: {retry_err}")

            if attempt < step.retries:
                backoff = step.backoff ** (attempt - 1)
                time.sleep(backoff)
                continue

    # All retries failed
    if step.critical:
        raise StepFailed(f"{step.name}: {last_err}") from last_err
    row_logger.warning(f"Non-critical step failed: {step.name} - {last_err}")


def _poll_verify(verify_fn: Callable, ctx: Any, timeout: float = 3.0, interval: float = 0.1):
    """Poll verification (replaces AHK WaitForVisible)."""
    import time
    start = time.time()
    while time.time() - start < timeout:
        if verify_fn(ctx):
            return
        time.sleep(interval)
    raise VerificationFailed("Verification timeout")


# Factories (used in workflows)
def click(ctl_name: str, screen: str = "erkeztetes", **kwargs) -> Step:
    from .controls import create_control
    from .controlmap import SCREENS

    def action(ctx):
        ctl = SCREENS[screen][ctl_name]
        ctrl = create_control(ctx.app.main_window, ctl)
        ctrl.click(**kwargs)
    return Step(name=f"click_{ctl_name}", action=action, **kwargs)


def set_text(ctl_name: str, value_key: str, screen: str = "erkeztetes", **kwargs) -> Step:
    from .controls import create_control
    from .controlmap import SCREENS

    def action(ctx):
        value = getattr(ctx.row_data, value_key, "") if hasattr(ctx.row_data, value_key) else ctx.row_data.get(value_key, "")
        ctl = SCREENS[screen][ctl_name]
        ctrl = create_control(ctx.app.main_window, ctl)
        ctrl.set_text(value)
    return Step(name=f"set_{ctl_name}", action=action, **kwargs)


def read_into(field: str, pattern: str = None, **kwargs) -> Step:
    """Read status/iktatószám from dialog or status bar into ctx."""
    def action(ctx):
        try:
            # Basic implementation - read from main window title or status
            if hasattr(ctx.app.main_window, 'window_text'):
                text = ctx.app.main_window.window_text()
                if pattern and pattern in text:
                    ctx.row_data[field] = text.split(pattern)[-1].strip()[:30]
                else:
                    ctx.row_data[field] = text[:50]
        except:
            ctx.row_data[field] = "READ_FAILED"
    return Step(name=f"read_{field}", action=action, **kwargs)
