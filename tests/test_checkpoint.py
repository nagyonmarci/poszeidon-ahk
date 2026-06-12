"""Tests for checkpoint and ExcelTable functionality."""
import pytest
from pathlib import Path
from poszeidon.checkpoint import ExcelTable, RunJournal
from tests.conftest import create_test_excel
from poszeidon.checkpoint import ExcelTable as ET  # for STATUS_COL


def test_exceltable_new_mode(tmp_path):
    excel_path = tmp_path / "test.xlsx"
    create_test_excel(excel_path, rows=3)

    table = ExcelTable(excel_path, "erkeztetes", mode="new")

    assert table.should_process(2) is True
    assert table.should_process(10) is False

    table.set_inprogress(2)
    assert table.ws.cell(2, ET.STATUS_COL).value == "FOLYAMATBAN"

    table.set_success(2, "IKT-00042")
    assert table.should_process(2) is False


def test_exceltable_retry_mode(tmp_path):
    excel_path = tmp_path / "retry.xlsx"
    create_test_excel(excel_path, rows=3)

    table = ExcelTable(excel_path, "erkeztetes", mode="retry")
    table.set_error(2, "mentés", "Control not found")

    table2 = ExcelTable(excel_path, "erkeztetes", mode="retry")
    assert table2.should_process(2) is True


def test_journal_reconcile(tmp_path):
    excel_path = tmp_path / "journal_test.xlsx"
    create_test_excel(excel_path, rows=3)

    journal = RunJournal(excel_path, "erkeztetes")
    journal.save(2, "OK IKT-00123", "success")

    table = ExcelTable(excel_path, "erkeztetes", mode="new")
    assert "OK IKT-00123" in str(table.ws.cell(2, 1).value)


def test_atomic_save_permission_error(tmp_path, monkeypatch):
    excel_path = tmp_path / "locked.xlsx"
    create_test_excel(excel_path)

    def fake_save(*args, **kwargs):
        raise PermissionError("Excel open")

    monkeypatch.setattr("openpyxl.Workbook.save", fake_save)

    table = ExcelTable(excel_path, "erkeztetes")
    table.set_success(2, "TEST-OK")  # should not crash, only journal updated
    assert table.journal.get_status(2) is not None
