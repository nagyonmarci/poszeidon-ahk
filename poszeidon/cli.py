"""Poszeidon CLI."""
import argparse
import sys
from pathlib import Path

from .config import Config
from .log import setup_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Poszeidon Automation Framework")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # run
    run_parser = subparsers.add_parser("run", help="Run a workflow")
    run_parser.add_argument("workflow", choices=["erkeztetes", "iktatas_helyben", "fedlapok"])
    run_parser.add_argument("--variant", default="email")
    run_parser.add_argument("--excel", type=Path, required=True)
    run_parser.add_argument("--mode", choices=["new", "retry", "retry-inprogress"], default="new")
    run_parser.add_argument("--rows", type=str, help="Row range e.g. 2-50")
    run_parser.add_argument("--max-rows", type=int, default=0)
    run_parser.add_argument("--dry-run", action="store_true")
    run_parser.add_argument("--timeout-scale", type=float, default=1.0)

    # inspect
    subparsers.add_parser("inspect", help="Inspect UI controls")

    # validate
    validate_parser = subparsers.add_parser("validate", help="Validate control map")
    validate_parser.add_argument("workflow", choices=["erkeztetes", "iktatas_helyben", "fedlapok"])
    validate_parser.add_argument("--variant", default="email")

    # login-test
    subparsers.add_parser("login-test", help="Test login workflow")

    args = parser.parse_args()

    setup_logging()
    config = Config.load()

    print(f"Poszeidon CLI - {args.command} {getattr(args, 'workflow', '')}")
    
    if args.command == "login-test":
        from .app import PoszeidonApp
        app = PoszeidonApp(config)
        if not app.connect():
            app.start()
        success = app.login()
        print(f"Login test: {'SUCCESS' if success else 'FAILED'}")
        return 0 if success else 1

    if args.command == "run":
        from .app import PoszeidonApp
        from .workflows.iktatas_helyben import IktatasHelybenWorkflow
        from .workflows.erkeztetes import ErkeztetesWorkflow

        app = PoszeidonApp(config)
        if not app.connect():
            if not app.start():
                print("Failed to start Poszeidon")
                return 1
            app.login()

        workflow_cls = {
            "iktatas_helyben": IktatasHelybenWorkflow,
            "erkeztetes": ErkeztetesWorkflow,
        }.get(args.workflow)

        if workflow_cls:
            wf = workflow_cls(app, str(args.excel), mode=args.mode, variant=args.variant)
            wf.run(max_rows=args.max_rows)
            print(f"Workflow {args.workflow} completed.")
            return 0

    if args.command == "run" and args.dry_run:
        print("DRY-RUN: Would process rows from Excel with verify-retry-recover cycle.")
        return 0

    print("Full workflow execution not yet wired (Phase 4 complete). Use --dry-run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
