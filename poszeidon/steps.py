"""Step-motor: verify-retry-recover ciklusba csomagolt lépések + StepList.

Egy workflow = Step-ek rendezett listája. A variáns = a lista néhány
soros szerkesztése (StepList.replace/insert/remove), nem másolt szkript.

A lépésgyár-függvények (click, set_text, choose, search_and_select, ...)
a workflow-szerzők tényleges API-ja: action + verify előre bekötve a
kontroll-térképhez.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable, TYPE_CHECKING

from .controlmap import MSG_FORM, SAVE_DLG, Screen
from .controls import Button, Checkbox, Combo, Edit, Memo, Radio, _poll
from .errors import (ConfigError, ControlNotFound, StepFailed,
                     VerificationFailed)

if TYPE_CHECKING:
    from .app import PoszeidonApp
    from .config import Config


# ---------------------------------------------------------------------------
# Sor-kontextus és lusta mezőhivatkozás
# ---------------------------------------------------------------------------

@dataclass
class RowContext:
    app: "PoszeidonApp"
    config: "Config"
    log: object                      # RowLogAdapter
    row_no: int = 0                  # 1-alapú Excel-sor
    row: dict[str, str] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    dry_run: bool = False


@dataclass(frozen=True)
class RowField:
    """Lusta hivatkozás egy Excel-mezőre; futáskor oldódik fel a ctx.row-ból.
    Így a lépéslista egyszer, deklaratívan épül fel, minden sor előtt."""
    name: str

    def __str__(self):
        return f"<sor mező: {self.name}>"


def resolve_value(value, ctx: RowContext) -> str:
    if isinstance(value, RowField):
        if value.name not in ctx.row:
            raise ConfigError(
                f"Hiányzó Excel-mező: {value.name!r}. "
                f"Lehetséges: {sorted(ctx.row)}")
        return ctx.row[value.name]
    if callable(value):
        return str(value(ctx))
    return str(value)


# ---------------------------------------------------------------------------
# Step
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    ok: bool
    attempts: int
    detail: str = ""


class Step:
    """Egy verifikált munkaegység. A run() a template:
    when? -> action -> verify (pollozva) -> retry backoff-fal."""

    def __init__(self, name: str,
                 action: Callable[[RowContext], None],
                 verify: Callable[[RowContext], bool] | None = None,
                 when: Callable[[RowContext], bool] | None = None,
                 retries: int | None = None,
                 backoff: float | None = None,
                 on_retry: Callable[[RowContext], None] | None = None,
                 critical: bool = True,
                 secret: bool = False,
                 describe: str = ""):
        self.name = name
        self.action = action
        self.verify = verify
        self.when = when
        self.retries = retries
        self.backoff = backoff
        self.on_retry = on_retry
        self.critical = critical
        self.secret = secret        # True -> értékek maszkolása a logban
        self.describe = describe    # dry-run kiíráshoz

    def run(self, ctx: RowContext) -> StepResult:
        log = ctx.log.with_step(self.name)
        if self.when is not None and not self.when(ctx):
            log.info("kihagyva (feltétel nem teljesül)")
            return StepResult(ok=True, attempts=0, detail="skipped")

        timeouts = ctx.config.timeouts
        retries = self.retries if self.retries is not None else timeouts.retry_attempts
        backoff = self.backoff if self.backoff is not None else timeouts.retry_backoff

        last_exc: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                log.debug("futtatás (%d/%d)", attempt, retries)
                self.action(ctx)
                if self.verify is not None:
                    if not _poll(lambda: self.verify(ctx),
                                 timeouts.verify_poll,
                                 timeouts.verify_interval):
                        raise VerificationFailed(
                            f"'{self.name}' verifikáció nem teljesült")
                log.debug("OK")
                return StepResult(ok=True, attempts=attempt)
            except (ControlNotFound, VerificationFailed) as exc:
                last_exc = exc
                log.warning("hiba (%d/%d): %s", attempt, retries, exc)
                shot = ctx.app.screenshot(
                    f"sor{ctx.row_no}_{self.name}_p{attempt}")
                if attempt < retries:
                    if self.on_retry is not None:
                        try:
                            self.on_retry(ctx)
                        except Exception as retry_exc:
                            log.warning("on_retry hiba: %s", retry_exc)
                    # A keretrendszer EGYETLEN sleep-helye: retry-backoff.
                    time.sleep(backoff ** (attempt - 1))
                else:
                    if self.critical:
                        raise StepFailed(self.name, exc,
                                         screenshot_path=shot) from exc
                    log.warning("nem kritikus lépés bukott, folytatás")
                    return StepResult(ok=False, attempts=attempt,
                                      detail=str(exc))
        # ide elvben nem jutunk
        raise StepFailed(self.name, last_exc or "ismeretlen hiba")


class StepList:
    """Név-validáló lépéslista-szerkesztő — a variánsok eszköze."""

    def __init__(self, steps: list[Step]):
        self.steps = list(steps)
        self._check_unique()

    def _check_unique(self):
        seen = set()
        for s in self.steps:
            if s.name in seen:
                raise ConfigError(f"Duplikált lépésnév: {s.name!r}")
            seen.add(s.name)

    def _index_of(self, name: str) -> int:
        for i, s in enumerate(self.steps):
            if s.name == name:
                return i
        raise ConfigError(
            f"Nincs ilyen lépés: {name!r}. "
            f"Lehetséges: {[s.name for s in self.steps]}")

    def replace(self, name: str, step: Step) -> "StepList":
        i = self._index_of(name)
        new = list(self.steps)
        new[i] = step
        return StepList(new)

    def insert_after(self, name: str, *steps: Step) -> "StepList":
        i = self._index_of(name)
        new = list(self.steps)
        new[i + 1:i + 1] = steps
        return StepList(new)

    def insert_before(self, name: str, *steps: Step) -> "StepList":
        i = self._index_of(name)
        new = list(self.steps)
        new[i:i] = steps
        return StepList(new)

    def remove(self, *names: str) -> "StepList":
        for n in names:
            self._index_of(n)  # validálás: létezik?
        return StepList([s for s in self.steps if s.name not in names])

    def names(self) -> list[str]:
        return [s.name for s in self.steps]

    def __iter__(self):
        return iter(self.steps)

    def __len__(self):
        return len(self.steps)


# ---------------------------------------------------------------------------
# Verify-segédek
# ---------------------------------------------------------------------------

def _appears_verify(appears: str | None,
                    appears_ctl: tuple[Screen, str] | None):
    """click() utáni kimenet-ellenőrzés: ablakosztály vagy kontroll megjelent."""
    if appears is not None:
        return lambda ctx: ctx.app.window_by_class(appears) is not None
    if appears_ctl is not None:
        screen, ctl_name = appears_ctl
        return lambda ctx: ctx.app.control(screen, ctl_name).is_visible()
    return None


def _mask(value, secret: bool) -> str:
    return "***" if secret else str(value)


# ---------------------------------------------------------------------------
# Lépésgyár-függvények — a workflow-szerzők API-ja
# ---------------------------------------------------------------------------

def click(name: str, screen: Screen, ctl_name: str, *,
          appears: str | None = None,
          appears_ctl: tuple[Screen, str] | None = None,
          **kw) -> Step:
    def action(ctx: RowContext):
        ctl = ctx.app.control(screen, ctl_name, Button)
        ctx.log.with_step(name).info("klikk: %s", ctl.ctl.classnn())
        ctl.click()

    return Step(name, action, verify=_appears_verify(appears, appears_ctl),
                describe=f"klikk: {screen.name}.{ctl_name}", **kw)


def set_text(name: str, screen: Screen, ctl_name: str, value, *,
             secret: bool = False, **kw) -> Step:
    def action(ctx: RowContext):
        text = resolve_value(value, ctx)
        ctx.log.with_step(name).info(
            "szöveg: %s <- %r", screen.get(ctl_name).classnn(),
            _mask(text, secret))
        ctx.app.control(screen, ctl_name, Edit).set_text(text)

    return Step(name, action, secret=secret,
                describe=f"szöveg: {screen.name}.{ctl_name} <- {value}", **kw)


def set_memo(name: str, screen: Screen, ctl_name: str, value, **kw) -> Step:
    def action(ctx: RowContext):
        text = resolve_value(value, ctx)
        ctx.log.with_step(name).info(
            "memo: %s <- %r", screen.get(ctl_name).classnn(), text)
        ctx.app.control(screen, ctl_name, Memo).set_text(text)

    return Step(name, action,
                describe=f"memo: {screen.name}.{ctl_name} <- {value}", **kw)


def choose(name: str, screen: Screen, ctl_name: str, value, **kw) -> Step:
    def action(ctx: RowContext):
        text = resolve_value(value, ctx)
        ctx.log.with_step(name).info(
            "combo: %s <- %r", screen.get(ctl_name).classnn(), text)
        ctx.app.control(screen, ctl_name, Combo).choose(text)

    return Step(name, action,
                describe=f"combo: {screen.name}.{ctl_name} <- {value}", **kw)


def select_radio(name: str, screen: Screen, ctl_name: str, **kw) -> Step:
    def action(ctx: RowContext):
        ctx.log.with_step(name).info(
            "rádió: %s", screen.get(ctl_name).classnn())
        ctx.app.control(screen, ctl_name, Radio).select()

    return Step(name, action,
                describe=f"rádió: {screen.name}.{ctl_name}", **kw)


def set_checkbox(name: str, screen: Screen, ctl_name: str,
                 state: bool = True, **kw) -> Step:
    def action(ctx: RowContext):
        ctx.log.with_step(name).info(
            "checkbox: %s <- %s", screen.get(ctl_name).classnn(), state)
        ctx.app.control(screen, ctl_name, Checkbox).set(state)

    return Step(name, action,
                describe=f"checkbox: {screen.name}.{ctl_name} <- {state}", **kw)


def press_keys(name: str, keys: str, **kw) -> Step:
    def action(ctx: RowContext):
        ctx.log.with_step(name).info("billentyűk a főablakra: %s", keys)
        ctx.app.send_keys(keys)

    return Step(name, action, describe=f"billentyűk: {keys}", **kw)


def dismiss_popup(name: str, key: str = "{ENTER}",
                  required: bool = False, **kw) -> Step:
    """Popup (TMessageForm / idegen ablak) lenyomása. required=True esetén
    hiba, ha nem volt popup — pl. a mentés-visszaigazolásnak lennie KELL."""

    def action(ctx: RowContext):
        dismissed = ctx.app.dismiss_popup(key=key)
        ctx.log.with_step(name).info(
            "popup %s (%s)", "lezárva" if dismissed else "nem volt", key)
        if required and not dismissed:
            raise VerificationFailed(f"'{name}': kötelező popup nem jelent meg")

    return Step(name, action, describe=f"popup-zárás ({key})", **kw)


def close_dialogs(name: str, **kw) -> Step:
    """A főablak feletti összes dialógus bezárása (az AHK vak Alt+F4-e
    helyett célzott ablak-enumeráció)."""

    def action(ctx: RowContext):
        count = ctx.app.close_dialogs_above_main()
        ctx.log.with_step(name).info("%d dialógus bezárva", count)

    return Step(name, action, describe="dialógusok bezárása", **kw)


def search_and_select(name: str, screen: Screen, *,
                      open_btn: str, edit: str, value,
                      ok_btn: str, close_btn: str | None = None,
                      combo: str | None = None, combo_value=None,
                      **kw) -> Step:
    """A ControlHelper.SearchAndSelect portja EGY kompozit lépésként,
    belső rész-verifikációkkal:
      nyitógomb -> kereső-edit megjelenik (= a klikk verifikációja)
      -> (opcionális szűrő-combo) -> érték + Enter -> OK -> (Bezárás)
    """

    def action(ctx: RowContext):
        log = ctx.log.with_step(name)
        t = ctx.config.timeouts

        log.info("kereső megnyitása: %s", screen.get(open_btn).classnn())
        ctx.app.control(screen, open_btn, Button).click()

        # A dialógus megjelenésének bizonyítéka: a kereső-edit elérhető.
        edit_ctl = ctx.app.control(screen, edit, Edit)
        edit_ctl.wait_visible(timeout=t.dialog_appear)

        if combo is not None and combo_value is not None:
            cv = resolve_value(combo_value, ctx)
            log.info("szűrő: %s <- %r", screen.get(combo).classnn(), cv)
            ctx.app.control(screen, combo, Combo).choose(cv)

        text = resolve_value(value, ctx)
        log.info("keresés: %r", text)
        edit_ctl.set_text(text)
        edit_ctl.send_keys("{ENTER}")

        log.info("OK: %s", screen.get(ok_btn).classnn())
        ctx.app.control(screen, ok_btn, Button).click()

        if close_btn is not None:
            close_ctl = ctx.app.control(screen, close_btn, Button)
            if close_ctl.exists(timeout=1.0):
                log.info("bezárás: %s", screen.get(close_btn).classnn())
                close_ctl.click()

    return Step(name, action,
                describe=f"kereső-dialógus: {screen.name}.{open_btn} "
                         f"-> {value}", **kw)


def read_into(name: str, screen: Screen, ctl_name: str, dest: str, *,
              pattern: str | None = None, **kw) -> Step:
    """Kontroll szövegének kiolvasása a ctx.outputs[dest]-be.
    pattern: regex, aminek illeszkednie kell (pl. iktatószám)."""

    def action(ctx: RowContext):
        log = ctx.log.with_step(name)
        text = ctx.app.control(screen, ctl_name).get_text()
        if pattern is not None:
            m = re.search(pattern, text)
            if not m:
                raise VerificationFailed(
                    f"'{name}': {screen.get(ctl_name).classnn()} szövege "
                    f"({text!r}) nem illeszkedik: {pattern!r}")
            text = m.group(0).strip()
        if not text:
            raise VerificationFailed(f"'{name}': üres kiolvasott érték")
        ctx.outputs[dest] = text
        log.info("kiolvasva: %s = %r", dest, text)

    return Step(name, action,
                describe=f"kiolvasás: {screen.name}.{ctl_name} -> {dest}", **kw)


def print_to_pdf(name: str, file_path_value, *,
                 save_edit_classnn: str = "Edit1", **kw) -> Step:
    """A ControlHelper.PrintToPDF portja: Ctrl+P -> Print dialógus ->
    Enter -> Mentés másként (#32770) fájlnévvel -> preview bezárása."""

    def _split_classnn(classnn: str) -> tuple[str, int]:
        from .controls import Ctl
        c = Ctl.from_classnn(classnn)
        return c.class_name, c.index

    def action(ctx: RowContext):
        log = ctx.log.with_step(name)
        t = ctx.config.timeouts
        file_path = resolve_value(file_path_value, ctx)

        log.info("Ctrl+P")
        ctx.app.send_keys("^p")
        print_win = ctx.app.wait_window_title_re(".*Print.*",
                                                 timeout=t.dialog_appear)
        print_win.send_keys("{ENTER}")

        save_win = ctx.app.wait_window_class(SAVE_DLG,
                                             timeout=t.dialog_appear)
        log.info("Mentés másként: %r", file_path)
        edit = save_win.child(*_split_classnn(save_edit_classnn))
        edit.wait("ready", timeout=t.control_ready)
        edit.set_text(file_path)
        edit.type_keys("{ENTER}")

        # Várjuk, hogy a mentés-dialógus eltűnjön.
        if not _poll(lambda: ctx.app.window_by_class(SAVE_DLG) is None,
                     t.save_settle, t.verify_interval):
            raise VerificationFailed("Mentés másként dialógus nem záródott be")

        # Előnézet bezárása, ha megjelent.
        from .controlmap import PREVIEW
        preview = ctx.app.window_by_class(PREVIEW)
        if preview is not None:
            log.info("előnézet bezárása")
            preview.close_alt_f4()

    return Step(name, action,
                describe=f"PDF nyomtatás -> {file_path_value}", **kw)


def custom(name: str, fn: Callable[[RowContext], None],
           verify: Callable[[RowContext], bool] | None = None,
           **kw) -> Step:
    return Step(name, fn, verify=verify, describe=f"egyedi: {name}", **kw)
