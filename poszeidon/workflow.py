"""Workflow-bázisosztály: a BaseFSM.ahk sor-loopjának utódja.

A leszármazott csak deklarál:
  - Excel-oszlopkiosztás + státuszoszlop
  - base_steps(): a lépéslista
  - variant_steps(): variánsonkénti lista-szerkesztés (opcionális)
A motor (run) végleges: checkpoint-sorrend, recovery-hívás, összegzés.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .app import PoszeidonApp
from .checkpoint import (ExcelTable, RunJournal, STATUS_ERROR_PREFIX,
                         STATUS_IN_PROGRESS, STATUS_OK_PREFIX)
from .config import Config
from .errors import ConfigError, FatalError, StepFailed
from .log import RowLogAdapter
from .recovery import RecoveryManager
from .steps import RowContext, StepList


@dataclass
class RunSummary:
    ok: int = 0
    failed: int = 0
    total_eligible: int = 0

    def __str__(self):
        return (f"Sikeres: {self.ok} | Hibás: {self.failed} | "
                f"Feldolgozható volt: {self.total_eligible}")


class Workflow:
    # ── A leszármazott deklarálja ──
    name: str = "base"
    variants: dict[str, str] = {}          # variáns -> leírás (--help-hez)
    screen = None
    excel_columns: dict[str, str] = {}     # oszlopbetű -> mezőnév
    status_col: str = ""
    output_cols: dict[str, str] = {}       # output-név -> oszlopbetű
    first_data_row: int = 2
    default_excel: str = ""                # alapértelmezett xlsx a data/ alatt

    def __init__(self, app: PoszeidonApp | None, table: ExcelTable,
                 journal: RunJournal, config: Config, logger,
                 variant: str | None = None):
        self.app = app
        self.table = table
        self.journal = journal
        self.config = config
        self.logger = logger
        if variant is None and self.variants:
            variant = next(iter(self.variants))  # első variáns az alapértelmezett
        if variant is not None and self.variants and variant not in self.variants:
            raise ConfigError(
                f"Ismeretlen variáns: {variant!r}. "
                f"Lehetséges: {sorted(self.variants)}")
        self.variant = variant

    # ── Felülírható pontok ──

    def base_steps(self) -> StepList:
        raise NotImplementedError

    def variant_steps(self, variant: str | None,
                      steps: StepList) -> StepList:
        return steps

    def row_done_marker(self, ctx: RowContext) -> str:
        return STATUS_OK_PREFIX

    def navigate_steps(self) -> StepList | None:
        """Hard restart utáni visszanavigálás a workflow képernyőjére.
        None = nincs automatizálva (kézi beavatkozás kell)."""
        return None

    # ── Motor ──

    def build_steps(self) -> StepList:
        return self.variant_steps(self.variant, self.base_steps())

    def _make_ctx(self, row_no: int, row: dict[str, str]) -> RowContext:
        return RowContext(
            app=self.app, config=self.config,
            log=RowLogAdapter(self.logger, row=f"sor{row_no}"),
            row_no=row_no, row=row, outputs={},
            dry_run=self.config.dry_run)

    def dry_run(self, mode: str) -> RunSummary:
        steps = self.build_steps()
        print(f"\n=== DRY-RUN: {self.name}"
              + (f" / variáns: {self.variant}" if self.variant else "")
              + f" (mód: {mode}) ===")
        print("\nLépésterv:")
        for i, step in enumerate(steps, 1):
            flags = []
            if not step.critical:
                flags.append("nem kritikus")
            if step.when is not None:
                flags.append("feltételes")
            suffix = f"  [{', '.join(flags)}]" if flags else ""
            print(f"  {i:2d}. {step.name}: {step.describe}{suffix}")
        rows = list(self.table.eligible_rows(mode))
        print(f"\nFeldolgozandó sorok ({len(rows)} db):")
        for row_no in rows:
            values = self.table.row_values(row_no)
            shown = ", ".join(f"{k}={v!r}" for k, v in values.items() if v)
            print(f"  sor {row_no}: {shown}")
        print()
        return RunSummary(total_eligible=len(rows))

    def run(self, mode: str, max_rows: int | None = None,
            row_range: tuple[int, int] | None = None) -> RunSummary:
        if self.config.dry_run:
            return self.dry_run(mode)
        if self.app is None:
            raise ConfigError("Élő futtatáshoz PoszeidonApp kell")

        steps = self.build_steps()  # egyszer épül, deklaratívan
        log = RowLogAdapter(self.logger)
        summary = RunSummary()

        # Journal-egyeztetés: zárolt Excel miatt elveszett státuszok pótlása.
        for report in self.journal.reconcile(self.table):
            log.warning("reconcile: %s", report)

        self.app.ensure_session()
        recovery = RecoveryManager(self.app, self.config, self.logger)

        rows = list(self.table.eligible_rows(mode))
        if row_range is not None:
            lo, hi = row_range
            rows = [r for r in rows if lo <= r <= hi]
        if max_rows is not None:
            rows = rows[:max_rows]
        summary.total_eligible = len(rows)
        log.info("%d feldolgozandó sor (mód: %s, variáns: %s)",
                 len(rows), mode, self.variant or "-")

        for row_no in rows:
            ctx = self._make_ctx(row_no, self.table.row_values(row_no))
            ctx.log.info("--- sor indul: %s ---", ctx.row)

            # Checkpoint-sorrend: FOLYAMATBAN a UI-érintés ELŐTT.
            self.journal.mark_in_progress(row_no)
            self.table.write_status(row_no, STATUS_IN_PROGRESS)
            self.table.save()

            try:
                self.app.activate_main()
                for step in steps:
                    step.run(ctx)
                # OK csak a verifikált lefutás UTÁN.
                self.table.write_outputs(row_no, ctx.outputs)
                self.table.write_status(row_no, self.row_done_marker(ctx))
                self.table.save()
                self.journal.mark_done(row_no, ctx.outputs)
                summary.ok += 1
                ctx.log.info("--- sor KÉSZ: %s ---",
                             self.row_done_marker(ctx))
            except StepFailed as exc:
                summary.failed += 1
                ctx.log.error("--- sor HIBA: %s ---", exc)
                self.table.write_status(
                    row_no, f"{STATUS_ERROR_PREFIX} {exc.step_name}: "
                            f"{exc.cause}")
                self.table.save()
                self.journal.mark_failed(row_no, str(exc))
                recovery.after_row_failure(navigate=self._navigate_fn(ctx))
            except FatalError:
                # checkpoint már lemezen; a CLI 2-es kóddal lép ki
                raise

        log.info("KÉSZ. %s", summary)
        return summary

    def _navigate_fn(self, ctx: RowContext):
        nav = self.navigate_steps()
        if nav is None:
            return None

        def navigate():
            for step in nav:
                step.run(ctx)

        return navigate
