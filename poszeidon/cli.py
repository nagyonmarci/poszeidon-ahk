"""Parancssori belépési pont.

  poszeidon run erkeztetes --variant email --excel data/adatok.xlsx
                           [--mode new|retry|retry-inprogress]
                           [--rows 2-50] [--max-rows 5]
                           [--dry-run] [--timeout-scale 2.0]
  poszeidon inspect  [--title-re ".*Érkeztetés.*"] [--out fa.json]
  poszeidon validate erkeztetes
  poszeidon login-test

Exit-kódok: 0 = minden sor OK, 1 = volt hibás sor, 2 = fatális hiba.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .checkpoint import ExcelTable, MODES, RunJournal
from .config import Config
from .errors import ConfigError, FatalError, PoszeidonError
from .log import setup_logging


def _parse_rows(spec: str) -> tuple[int, int]:
    try:
        lo, hi = spec.split("-", 1)
        return int(lo), int(hi)
    except ValueError:
        raise ConfigError(f"Hibás sortartomány: {spec!r} (forma: 2-50)")


def build_parser() -> argparse.ArgumentParser:
    from .workflows import WORKFLOWS

    p = argparse.ArgumentParser(
        prog="poszeidon",
        description="Poszeidon UI-automatizálási keretrendszer (pywinauto)")
    sub = p.add_subparsers(dest="command", required=True)

    # run
    run = sub.add_parser("run", help="workflow futtatása")
    run.add_argument("workflow", choices=sorted(WORKFLOWS),
                     help="futtatandó workflow")
    run.add_argument("--variant", default=None,
                     help="workflow-variáns (lásd a workflow leírását)")
    run.add_argument("--excel", default=None,
                     help="xlsx útvonal (alapértelmezés: data/<workflow xlsx>)")
    run.add_argument("--mode", choices=MODES, default="new",
                     help="new: csak üres státuszú sorok; retry: Hiba:-sorok; "
                          "retry-inprogress: FOLYAMATBAN-sorok (óvatosan!)")
    run.add_argument("--rows", default=None,
                     help="sortartomány-szűkítés, pl. 2-50")
    run.add_argument("--max-rows", type=int, default=None,
                     help="legfeljebb ennyi sor (első éles próbához)")
    run.add_argument("--dry-run", action="store_true",
                     help="lépésterv + sorok kiírása, UI-hívás nélkül")
    run.add_argument("--timeout-scale", type=float, default=1.0,
                     help="minden időkorlát szorzója (terhelt szerverhez)")

    # inspect
    ins = sub.add_parser("inspect", help="ablakstruktúra-dump (élő app)")
    ins.add_argument("--title-re", default=None,
                     help="ablakcím-regex (alapértelmezés: főablak)")
    ins.add_argument("--depth", type=int, default=10)
    ins.add_argument("--only-visible", action="store_true",
                     help="csak látható kontrollok")
    ins.add_argument("--out", default=None, help="teljes fa JSON-ba")

    # validate
    val = sub.add_parser("validate",
                         help="kontroll-térkép ellenőrzése élő app ellen")
    val.add_argument("workflow", choices=sorted(WORKFLOWS))

    # login-test
    sub.add_parser("login-test",
                   help="csak a bejelentkezés futtatása (LOGIN térkép teszt)")

    return p


def _make_workflow(args, config: Config, logger):
    from .app import PoszeidonApp
    from .workflows import WORKFLOWS

    wf_cls = WORKFLOWS[args.workflow]

    excel = Path(args.excel) if args.excel else (
        config.data_dir / wf_cls.default_excel)
    table = ExcelTable(
        path=excel,
        columns=wf_cls.excel_columns,
        status_col=wf_cls.status_col,
        output_cols=wf_cls.output_cols,
        first_data_row=wf_cls.first_data_row,
        log=logger)
    table.load()

    journal = RunJournal(
        config.journal_dir / f"{wf_cls.name}_{excel.stem}.json")

    app = None
    if not config.dry_run:
        from .backend import Win32Backend
        app = PoszeidonApp(Win32Backend(), config, logger)

    return wf_cls(app=app, table=table, journal=journal,
                  config=config, logger=logger, variant=args.variant)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "run":
        config = Config.load(timeout_scale=args.timeout_scale,
                             dry_run=args.dry_run)
        logger = setup_logging(config.log_dir, args.workflow)
        try:
            wf = _make_workflow(args, config, logger)
            row_range = _parse_rows(args.rows) if args.rows else None
            summary = wf.run(args.mode, max_rows=args.max_rows,
                             row_range=row_range)
            print(summary)
            return 0 if summary.failed == 0 else 1
        except FatalError as exc:
            logger.error("FATÁLIS: %s", exc)
            return 2
        except (ConfigError, PoszeidonError) as exc:
            logger.error("%s", exc)
            return 2

    config = Config.load()
    logger = setup_logging(config.log_dir, args.command,
                           console_level=logging.WARNING)

    try:
        if args.command == "inspect":
            from .inspect_tool import run_inspect
            return run_inspect(args, config, logger)
        if args.command == "validate":
            from .inspect_tool import run_validate
            return run_validate(args, config, logger)
        if args.command == "login-test":
            from .app import PoszeidonApp
            from .backend import Win32Backend
            app = PoszeidonApp(Win32Backend(), config, logger)
            try:
                app.connect()
            except Exception:
                app.start()
            app.login()
            print("Bejelentkezés OK")
            return 0
    except (ConfigError, PoszeidonError) as exc:
        print(f"Hiba: {exc}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    sys.exit(main())
