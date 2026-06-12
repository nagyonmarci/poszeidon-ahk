"""Workflow-motor: checkpoint-sorrend, hibakezelés, dry-run, resume."""

import logging

import pytest

from poszeidon.checkpoint import ExcelTable, RunJournal, STATUS_IN_PROGRESS
from poszeidon.errors import FatalError, VerificationFailed
from poszeidon.steps import StepList, custom
from poszeidon.workflow import Workflow

from conftest import make_xlsx

LOG = logging.getLogger("test")


class MiniWorkflow(Workflow):
    """Kétlépéses teszt-workflow: 'munka' + 'kiolvasas' (id az outputba)."""
    name = "mini"
    excel_columns = {"A": "nev"}
    status_col = "B"
    output_cols = {"id": "C"}

    fail_on_rows: set[int] = set()
    fatal_on_rows: set[int] = set()
    processed: list[int]

    def row_done_marker(self, ctx):
        return f"OK {ctx.outputs.get('id', '')}".strip()

    def base_steps(self) -> StepList:
        def munka(ctx):
            if ctx.row_no in self.fatal_on_rows:
                raise FatalError("végzetes")
            if ctx.row_no in self.fail_on_rows:
                raise VerificationFailed("nem ment")
            self.processed.append(ctx.row_no)

        def kiolvas(ctx):
            ctx.outputs["id"] = f"ID-{ctx.row_no}"

        return StepList([
            custom("munka", munka, retries=2),
            custom("kiolvasas", kiolvas),
        ])


@pytest.fixture
def make_workflow(tmp_path, app, test_config, logger):
    def factory(rows, **attrs):
        path = make_xlsx(tmp_path / "mini.xlsx", ["nev", "statusz", "id"],
                         rows)
        table = ExcelTable(path=path, columns=MiniWorkflow.excel_columns,
                           status_col="B", output_cols={"id": "C"},
                           first_data_row=2, log=LOG)
        table.load()
        journal = RunJournal(tmp_path / "runs" / "mini.json")
        wf = MiniWorkflow(app=app, table=table, journal=journal,
                          config=test_config, logger=logger)
        wf.processed = []
        wf.fail_on_rows = attrs.get("fail_on_rows", set())
        wf.fatal_on_rows = attrs.get("fatal_on_rows", set())
        return wf
    return factory


def test_happy_path_writes_ok_and_outputs(make_workflow):
    wf = make_workflow([["alma", "", ""], ["körte", "", ""]])
    summary = wf.run("new")

    assert summary.ok == 2 and summary.failed == 0
    assert wf.table.status(2) == "OK ID-2"
    assert wf.table.status(3) == "OK ID-3"
    assert wf.journal.entry(2)["state"] == "done"


def test_failed_row_gets_hiba_status_and_run_continues(make_workflow):
    wf = make_workflow([["alma", "", ""], ["körte", "", ""]],
                       fail_on_rows={2})
    summary = wf.run("new")

    assert summary.ok == 1 and summary.failed == 1
    assert wf.table.status(2).startswith("Hiba: munka:")
    assert wf.table.status(3) == "OK ID-3"
    assert wf.journal.entry(2)["state"] == "failed"


def test_crash_mid_row_leaves_folyamatban(make_workflow):
    """FatalError (== folyamat-halál modellje) után a sor FOLYAMATBAN
    marad — ezt 'new'/'retry' mód nem veszi fel újra."""
    wf = make_workflow([["alma", "", ""]], fatal_on_rows={2})
    with pytest.raises(FatalError):
        wf.run("new")

    # újratöltjük a lemezről: a FOLYAMATBAN kiíródott a UI-érintés előtt
    wf.table.load()
    assert wf.table.status(2) == STATUS_IN_PROGRESS
    assert list(wf.table.eligible_rows("new")) == []
    assert list(wf.table.eligible_rows("retry")) == []
    assert list(wf.table.eligible_rows("retry-inprogress")) == [2]


def test_resume_skips_done_rows(make_workflow):
    wf = make_workflow([["alma", "OK ID-2", "ID-2"], ["körte", "", ""]])
    summary = wf.run("new")
    assert summary.ok == 1
    assert wf.processed == [3]  # a kész sorhoz hozzá se nyúlt


def test_retry_mode_only_touches_error_rows(make_workflow):
    wf = make_workflow([["alma", "Hiba: munka: x", ""],
                        ["körte", "", ""]])
    summary = wf.run("retry")
    assert summary.ok == 1
    assert wf.processed == [2]
    assert wf.table.status(2) == "OK ID-2"


def test_max_rows_and_row_range(make_workflow):
    wf = make_workflow([["a", "", ""], ["b", "", ""], ["c", "", ""]])
    summary = wf.run("new", max_rows=2)
    assert summary.ok == 2 and wf.processed == [2, 3]

    wf2 = make_workflow([["a", "", ""], ["b", "", ""], ["c", "", ""]])
    summary = wf2.run("new", row_range=(4, 4))
    assert summary.ok == 1 and wf2.processed == [4]


def test_dry_run_touches_nothing(make_workflow, test_config, capsys):
    wf = make_workflow([["alma", "", ""]])
    wf.config = type(test_config)(
        exe_path=test_config.exe_path, data_dir=test_config.data_dir,
        log_dir=test_config.log_dir,
        screenshot_dir=test_config.screenshot_dir,
        journal_dir=test_config.journal_dir,
        timeouts=test_config.timeouts, dry_run=True)

    summary = wf.run("new")
    out = capsys.readouterr().out
    assert "DRY-RUN" in out and "munka" in out and "alma" in out
    assert summary.total_eligible == 1
    assert wf.processed == []           # semmi nem futott
    assert wf.table.status(2) == ""     # semmi nem íródott
