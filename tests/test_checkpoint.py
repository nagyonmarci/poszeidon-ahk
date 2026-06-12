"""ExcelTable + RunJournal: státusz-szemantika, eligibility, reconcile."""

import logging

import pytest
from openpyxl import load_workbook

from poszeidon.checkpoint import (ExcelTable, RunJournal, STATUS_IN_PROGRESS,
                                  _col_index)
from poszeidon.errors import ConfigError

from conftest import make_xlsx

LOG = logging.getLogger("test")

COLUMNS = {"A": "mod", "B": "nev"}


def make_table(tmp_path, rows):
    path = make_xlsx(tmp_path / "data.xlsx", ["mod", "nev", "statusz"], rows)
    table = ExcelTable(path=path, columns=COLUMNS, status_col="C",
                       output_cols={"id": "C"}, first_data_row=2, log=LOG)
    table.load()
    return table


def test_col_index():
    assert _col_index("A") == 1
    assert _col_index("Z") == 26
    assert _col_index("AA") == 27
    with pytest.raises(ConfigError):
        _col_index("4")


def test_row_values_and_last_row(tmp_path):
    table = make_table(tmp_path, [["email", "Cég Kft", ""],
                                  ["postai", "Másik Bt", ""]])
    assert table.last_row() == 3
    assert table.row_values(2) == {"mod": "email", "nev": "Cég Kft"}


def test_eligibility_modes(tmp_path):
    table = make_table(tmp_path, [
        ["email", "A", ""],                 # 2: új
        ["email", "B", "OK 12345"],         # 3: kész
        ["email", "C", "Hiba: mentes: x"],  # 4: újrázható
        ["email", "D", STATUS_IN_PROGRESS], # 5: kézi ellenőrzés
        ["", "", ""],                       # 6: üres A -> kihagyás
        ["email", "F", ""],                 # 7: új
    ])
    assert list(table.eligible_rows("new")) == [2, 7]
    assert list(table.eligible_rows("retry")) == [4]
    assert list(table.eligible_rows("retry-inprogress")) == [5]
    with pytest.raises(ConfigError):
        list(table.eligible_rows("minden"))


def test_output_guard_blocks_reprocessing(tmp_path):
    """Külön output-oszlopban lévő érték akkor is véd, ha a státuszt
    kézzel kitörölték."""
    path = make_xlsx(tmp_path / "d.xlsx", ["mod", "nev", "statusz", "id"],
                     [["email", "A", "", "9999"],   # van outputja!
                      ["email", "B", "", ""]])
    table = ExcelTable(path=path, columns=COLUMNS, status_col="C",
                       output_cols={"id": "D"}, first_data_row=2, log=LOG)
    table.load()
    assert list(table.eligible_rows("new")) == [3]


def test_write_and_save_roundtrip(tmp_path):
    table = make_table(tmp_path, [["email", "A", ""]])
    table.write_status(2, "OK 123")
    table.write_outputs(2, {"id": "123", "ismeretlen": "eldobva"})
    table.save()

    wb = load_workbook(table.path)
    assert wb.active.cell(row=2, column=3).value == "123"  # id a C-be
    # nincs .tmp maradvány
    assert not list(tmp_path.glob("*.tmp.xlsx"))


def test_journal_states_and_reconcile(tmp_path):
    table = make_table(tmp_path, [["email", "A", ""]])
    journal = RunJournal(tmp_path / "runs" / "j.json")

    journal.mark_in_progress(2)
    assert journal.entry(2)["state"] == "in_progress"
    journal.mark_done(2, {"id": "777"})
    assert journal.entry(2)["outputs"] == {"id": "777"}

    # Excel üres maradt (pl. zárolt mentés) -> reconcile visszaírja
    reports = journal.reconcile(table)
    assert len(reports) == 1
    assert table.status(2) == "OK 777"
    # másodszor már nincs teendő
    assert journal.reconcile(table) == []


def test_journal_failed_no_reconcile(tmp_path):
    table = make_table(tmp_path, [["email", "A", ""]])
    journal = RunJournal(tmp_path / "j.json")
    journal.mark_failed(2, "Hiba: mentes")
    assert journal.reconcile(table) == []
    assert table.status(2) == ""
