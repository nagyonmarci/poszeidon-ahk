"""Workflow engine with RowContext and composable StepList.

Supports variant handling via small list edits instead of code duplication.
"""
from dataclasses import dataclass
from typing import Any, List
import logging

from .steps import Step, StepList, run_step
from .checkpoint import ExcelTable
from .recovery import RecoveryManager
from .errors import StepFailed, FatalError
from .log import RowLogAdapter


logger = logging.getLogger(__name__)


@dataclass
class RowContext:
    row: int
    row_data: dict
    app: Any
    table: ExcelTable
    variant: str = "default"


class Workflow:
    """Base class for all workflows."""
    name: str
    steps: List[Step]

    def __init__(self, app: Any, excel_path: str, mode: str = "new", variant: str = "email"):
        self.app = app
        self.table = ExcelTable(excel_path, self.name, mode=mode)
        self.variant = variant
        self.recovery = RecoveryManager(app)
        self.logger = logging.getLogger(self.name)

    def get_steps(self, variant: str) -> StepList:
        """Override in subclass. Use base_steps() + variant editing."""
        steps = self.base_steps()
        if variant != "email":
            steps = self.variant_steps(variant, steps)
        return steps

    def base_steps(self) -> StepList:
        raise NotImplementedError

    def variant_steps(self, variant: str, steps: StepList) -> StepList:
        """Default: no-op. Subclasses implement small diffs."""
        return steps

    def run(self, max_rows: int = 0, row_range: str = None):
        """Main run loop with checkpoint + recovery."""
        row_logger = RowLogAdapter(self.logger, {})

        for row in range(2, self.table.ws.max_row + 1):
            if max_rows and (row - 1) > max_rows:
                break
            if not self.table.should_process(row):
                continue

            row_data = self.table.get_row_data(row)
            ctx = RowContext(row=row, row_data=row_data, app=self.app, table=self.table, variant=self.variant)

            row_logger.extra = {"row": row, "step": "START"}
            row_logger.info(f"Processing row {row} (variant={self.variant})")

            self.table.set_inprogress(row)

            try:
                steps = self.get_steps(self.variant)
                for step in steps:
                    row_logger.extra["step"] = step.name
                    run_step(step, ctx, row_logger)
                self.table.set_success(row, "OK")
            except StepFailed as e:
                self.table.set_error(row, e.args[0].split(':')[0], str(e))
                if not self.recovery.after_row_failure(row, e):
                    raise FatalError("Recovery failed") from e
            except Exception as e:
                self.table.set_error(row, "unknown", str(e))
                raise

        logger.info(f"Workflow {self.name} finished")


# Registry for CLI
WORKFLOWS = {}
def register(cls):
    WORKFLOWS[cls.name] = cls
    return cls
