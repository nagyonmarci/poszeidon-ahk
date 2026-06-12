"""Checkpoint és idempotencia: Excel-státuszoszlop (openpyxl) + sidecar JSON.

Státusz-szemantika (AHK-kompatibilis):
  (üres)         soha nem próbált          -> 'new' mód feldolgozza
  FOLYAMATBAN    sor közben szakadt meg    -> csak 'retry-inprogress' újrázza
                 (a regisztráció a Poszeidonban átmehetett — kézi ellenőrzés!)
  OK ...         kész (ID-t is hordozhat)  -> soha nem újrázzuk
  Hiba: ...      bukott, biztonságosan újrázható -> 'retry' mód feldolgozza

A FOLYAMATBAN a UI-érintés ELŐTT, az OK csak a verifikált mentés UTÁN
íródik — ezért nem duplikál az újraindítás.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Iterator

from openpyxl import load_workbook

from .errors import ConfigError

STATUS_IN_PROGRESS = "FOLYAMATBAN"
STATUS_OK_PREFIX = "OK"
STATUS_ERROR_PREFIX = "Hiba:"

MODES = ("new", "retry", "retry-inprogress")


def _col_index(letter: str) -> int:
    """Oszlopbetű -> 1-alapú index ('A'->1, 'AA'->27)."""
    idx = 0
    for ch in letter.strip().upper():
        if not ("A" <= ch <= "Z"):
            raise ConfigError(f"Érvénytelen oszlopbetű: {letter!r}")
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


class ExcelTable:
    """Egy workflow Excel-táblája: adatoszlopok + státuszoszlop + outputok."""

    def __init__(self, path: Path, columns: dict[str, str], status_col: str,
                 output_cols: dict[str, str], first_data_row: int, log):
        self.path = Path(path)
        self.columns = columns            # oszlopbetű -> mezőnév
        self.status_col = status_col
        self.output_cols = output_cols    # output-név -> oszlopbetű
        self.first_data_row = first_data_row
        self.log = log
        self._wb = None
        self._ws = None

    def load(self) -> None:
        if not self.path.exists():
            raise ConfigError(f"Excel fájl nem található: {self.path}")
        self._wb = load_workbook(self.path)
        self._ws = self._wb.active
        self.log.info("Excel betöltve: %s (%d sor)", self.path, self.last_row())

    def _require_ws(self):
        if self._ws is None:
            raise ConfigError("ExcelTable.load() nem futott le")
        return self._ws

    def last_row(self) -> int:
        """Utolsó sor, ahol az A oszlop nem üres."""
        ws = self._require_ws()
        last = 0
        for row in range(self.first_data_row, ws.max_row + 1):
            if self._cell_str(row, 1):
                last = row
        return last

    def _cell_str(self, row: int, col: int) -> str:
        value = self._require_ws().cell(row=row, column=col).value
        return "" if value is None else str(value).strip()

    def row_values(self, row_no: int) -> dict[str, str]:
        return {field: self._cell_str(row_no, _col_index(letter))
                for letter, field in self.columns.items()}

    def status(self, row_no: int) -> str:
        return self._cell_str(row_no, _col_index(self.status_col))

    def _has_output(self, row_no: int) -> bool:
        for letter in self.output_cols.values():
            if letter == self.status_col:
                continue  # a státuszoszlopot a status() már kezeli
            if self._cell_str(row_no, _col_index(letter)):
                return True
        return False

    def eligible_rows(self, mode: str) -> Iterator[int]:
        if mode not in MODES:
            raise ConfigError(f"Ismeretlen mód: {mode!r}. Lehetséges: {MODES}")
        for row_no in range(self.first_data_row, self.last_row() + 1):
            if not self._cell_str(row_no, 1):
                continue  # üres A oszlop -> kihagyás
            if self._has_output(row_no):
                continue  # duplikáció-őr: már van kimenete, hozzá se nyúlunk
            status = self.status(row_no)
            if mode == "new" and status == "":
                yield row_no
            elif mode == "retry" and status.startswith(STATUS_ERROR_PREFIX):
                yield row_no
            elif mode == "retry-inprogress" and status == STATUS_IN_PROGRESS:
                yield row_no

    def write_status(self, row_no: int, value: str) -> None:
        ws = self._require_ws()
        ws.cell(row=row_no, column=_col_index(self.status_col), value=value)

    def write_outputs(self, row_no: int, outputs: dict[str, str]) -> None:
        ws = self._require_ws()
        for name, value in outputs.items():
            letter = self.output_cols.get(name)
            if letter is None:
                continue
            ws.cell(row=row_no, column=_col_index(letter), value=value)

    def save(self) -> None:
        """Atomikus(-szerű) mentés: tmp fájl + os.replace.

        Ha az xlsx nyitva van Excelben (PermissionError), érthető hibát
        adunk — az adat a RunJournalban ilyenkor is megvan.
        """
        if self._wb is None:
            raise ConfigError("ExcelTable.load() nem futott le")
        tmp = self.path.with_suffix(".tmp.xlsx")
        try:
            self._wb.save(tmp)
            os.replace(tmp, self.path)
        except PermissionError as exc:
            raise ConfigError(
                f"Nem tudom menteni: {self.path} — zárd be az Excelben! "
                f"(Az eredmények a futásnaplóban megvannak.) {exc}") from exc
        finally:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass


class RunJournal:
    """Sidecar JSON: runs/<workflow>_<excel-törzs>.json.

    Túléli az Excel-fájl zárolása miatti mentési hibákat; induláskor a
    reconcile() jelzi, ha a journal szerint kész sor az Excelben üres.
    Szándékosan buta: minden hívás teljes read-modify-write.
    """

    def __init__(self, path: Path):
        self.path = Path(path)

    def _read(self) -> dict:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, self.path)

    def _mark(self, row_no: int, state: str, **extra) -> None:
        data = self._read()
        data[str(row_no)] = {
            "state": state,
            "ts": datetime.now().isoformat(timespec="seconds"),
            **extra,
        }
        self._write(data)

    def mark_in_progress(self, row_no: int) -> None:
        self._mark(row_no, "in_progress")

    def mark_done(self, row_no: int, outputs: dict) -> None:
        self._mark(row_no, "done", outputs=outputs)

    def mark_failed(self, row_no: int, error: str) -> None:
        self._mark(row_no, "failed", error=error)

    def entry(self, row_no: int) -> dict | None:
        return self._read().get(str(row_no))

    def reconcile(self, table: ExcelTable) -> list[str]:
        """Eltérések: journal=done, de Excel-státusz üres (pl. zárolt mentés).
        Visszaírja a hiányzó státuszt + outputokat, és jelentést ad."""
        reports: list[str] = []
        data = self._read()
        for key, entry in sorted(data.items(), key=lambda kv: int(kv[0])):
            if entry.get("state") != "done":
                continue
            row_no = int(key)
            if table.status(row_no) == "":
                outputs = entry.get("outputs", {})
                table.write_outputs(row_no, outputs)
                table.write_status(
                    row_no, f"{STATUS_OK_PREFIX} {outputs.get('id', '')}".strip())
                reports.append(
                    f"sor {row_no}: journal szerint kész, Excel üres volt "
                    f"-> státusz visszaírva")
        if reports:
            table.save()
        return reports
