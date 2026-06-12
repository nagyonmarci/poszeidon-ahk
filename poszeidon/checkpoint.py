"""Checkpoint and journal system for idempotent Excel processing."""
from pathlib import Path
import json
from datetime import datetime
from openpyxl import load_workbook, Workbook
from openpyxl.utils import get_column_letter
import os

from .errors import PoszeidonError
from .log import RowLogAdapter, save_screenshot


class RunJournal:
    """Sidecar JSON journal for atomic state when Excel is locked."""
    def __init__(self, excel_path: Path, workflow: str):
        self.workflow = workflow
        self.journal_path = Path("runs") / f"{workflow}_{excel_path.stem}.json"
        self.journal_path.parent.mkdir(exist_ok=True)
        self.data = self._load()

    def _load(self) -> dict:
        if self.journal_path.exists():
            try:
                with open(self.journal_path, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save(self, row: int, status: str, message: str = "") -> None:
        self.data[str(row)] = {
            "status": status,
            "message": message,
            "timestamp": datetime.now().isoformat(),
        }
        with open(self.journal_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def get_status(self, row: int) -> str | None:
        return self.data.get(str(row), {}).get("status")


class ExcelTable:
    """Manages Excel with atomic writes and FOLYAMATBAN/OK/Hiba semantics."""
    STATUS_COL = 1      # A = státusz
    OUTPUT_COL = 2      # B = eredmény (pl. iktatószám)

    def __init__(self, path: Path, workflow: str, mode: str = "new"):
        self.path = path
        self.workflow = workflow
        self.mode = mode
        self.journal = RunJournal(path, workflow)
        self.wb = None
        self.ws = None
        self._load()

    def _load(self):
        if self.path.exists():
            self.wb = load_workbook(self.path)
        else:
            self.wb = Workbook()
        self.ws = self.wb.active
        self._reconcile_journal()

    def _reconcile_journal(self):
        """Merge journal back into Excel if Excel was locked."""
        for row_str, entry in self.journal.data.items():
            row = int(row_str)
            if row <= self.ws.max_row:
                self.ws.cell(row, self.STATUS_COL).value = entry["status"]
                if entry.get("message"):
                    self.ws.cell(row, self.OUTPUT_COL).value = entry["message"]

    def should_process(self, row: int) -> bool:
        """Decide based on status and mode (AHK-compatible semantics)."""
        if row > self.ws.max_row:
            return False
        cell = self.ws.cell(row, self.STATUS_COL)
        status = (cell.value or "").strip()

        if not status:
            return self.mode in ("new", "retry-inprogress")
        if "OK" in status:
            return False
        if "FOLYAMATBAN" in status:
            return self.mode == "retry-inprogress"
        if "Hiba:" in status:
            return self.mode in ("retry", "retry-inprogress")
        return False

    def set_inprogress(self, row: int) -> None:
        """Mark as FOLYAMATBAN before UI touch."""
        self.ws.cell(row, self.STATUS_COL).value = "FOLYAMATBAN"
        self._save()

    def set_success(self, row: int, result: str = "") -> None:
        """Mark as OK only after full verification."""
        self.ws.cell(row, self.STATUS_COL).value = f"OK {result}"
        if result:
            self.ws.cell(row, self.OUTPUT_COL).value = result
        self.journal.save(row, f"OK {result}")
        self._save()

    def set_error(self, row: int, step_name: str, message: str) -> None:
        """Record error safely for retry."""
        error_msg = f"Hiba: {step_name}: {message}"
        self.ws.cell(row, self.STATUS_COL).value = error_msg
        self.journal.save(row, error_msg, message)
        self._save()

    def _save(self):
        """Atomic save using temp file + os.replace."""
        tmp_path = self.path.with_suffix(".tmp.xlsx")
        try:
            self.wb.save(tmp_path)
            os.replace(tmp_path, self.path)
        except PermissionError:
            # Excel open → only journal is updated (already done)
            save_screenshot(f"excel_locked_row_{self.ws.title}_{datetime.now().strftime('%H%M')}")
            pass
        except Exception as e:
            raise PoszeidonError(f"Failed to save Excel: {e}") from e

    def get_row_data(self, row: int) -> dict:
        """Return row as dict using header row."""
        if row < 2 or row > self.ws.max_row:
            return {}
        headers = [cell.value for cell in self.ws[1]]
        return {
            str(headers[i] or f"col_{i}").lower().strip(): self.ws.cell(row, i+1).value
            for i in range(len(headers))
            if headers[i]
        }
