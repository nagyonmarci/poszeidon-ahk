"""Bejelentkezés a Poszeidonba — a hard restart (recovery L3) része.

FIGYELEM: a controlmap.LOGIN bejegyzései PLACEHOLDER-ek! Kitöltés:
  1. indítsd el a Poszeidont a login-képernyőig
  2. poszeidon inspect
  3. írd át a controlmap.LOGIN 3 bejegyzését a valós ClassNN-ekre
  4. ellenőrzés: poszeidon login-test

Nem Excel-vezérelt, ezért nem Workflow-leszármazott: csak egy StepList,
amit a run_login() futtat ugyanazzal a Step-motorral.
"""

from __future__ import annotations

from .. import controlmap
from ..config import Config, Credentials
from ..controls import _poll
from ..errors import VerificationFailed
from ..log import RowLogAdapter
from ..steps import RowContext, StepList, click, custom, set_text


def _wait_main(ctx: RowContext) -> None:
    # A főablak megjelenése lassú lehet (app_start deadline-nal pollozunk).
    if not _poll(ctx.app.is_at_main, ctx.config.timeouts.app_start, 0.5):
        raise VerificationFailed("Főablak nem jelent meg a login után")


def login_steps(creds: Credentials) -> StepList:
    S = controlmap.LOGIN
    return StepList([
        set_text("felhasznalonev", S, "edit_username", creds.username),
        # secret=True: a jelszó a logban ***-ként jelenik meg
        set_text("jelszo", S, "edit_password", creds.password, secret=True),
        click("belepes", S, "btn_login"),
        custom("foablak_megjelenik", fn=_wait_main, retries=1),
    ])


def run_login(app, config: Config, logger) -> None:
    creds = Credentials.load()
    ctx = RowContext(app=app, config=config,
                     log=RowLogAdapter(logger, row="login"))
    for step in login_steps(creds):
        step.run(ctx)
    logger.info("Bejelentkezés kész: %s", creds.username)
