"""Step-motor: retry/verify/when/critical + StepList-szerkesztés."""

import pytest

from poszeidon.errors import (ConfigError, StepFailed, VerificationFailed)
from poszeidon.steps import (RowContext, RowField, Step, StepList, custom,
                             resolve_value)

from conftest import FakeBackend


@pytest.fixture
def ctx(app, test_config, row_log):
    return RowContext(app=app, config=test_config, log=row_log,
                      row_no=2, row={"szervezet": "Cég Kft"})


# ── resolve_value / RowField ──

def test_rowfield_resolves_lazily(ctx):
    assert resolve_value(RowField("szervezet"), ctx) == "Cég Kft"
    assert resolve_value("fix érték", ctx) == "fix érték"


def test_rowfield_missing_field(ctx):
    with pytest.raises(ConfigError, match="Hiányzó Excel-mező"):
        resolve_value(RowField("nincs_ilyen"), ctx)


# ── Step.run ──

def test_step_retries_then_succeeds(ctx):
    calls = []

    def flaky(c):
        calls.append(1)
        if len(calls) < 3:
            raise VerificationFailed("még nem")

    result = Step("flaky", flaky, retries=3).run(ctx)
    assert result.ok and result.attempts == 3


def test_step_exhausts_retries_critical(ctx):
    def always_fails(c):
        raise VerificationFailed("soha")

    with pytest.raises(StepFailed) as exc_info:
        Step("bukik", always_fails, retries=2).run(ctx)
    assert exc_info.value.step_name == "bukik"


def test_step_noncritical_returns_failure(ctx):
    def always_fails(c):
        raise VerificationFailed("soha")

    result = Step("opcionalis", always_fails, retries=2,
                  critical=False).run(ctx)
    assert not result.ok and result.attempts == 2


def test_step_when_skips(ctx):
    ran = []
    result = Step("felteteles", lambda c: ran.append(1),
                  when=lambda c: False).run(ctx)
    assert result.ok and result.detail == "skipped" and not ran


def test_step_verify_polled(ctx):
    """A verify pollozva fut: az action után késve beálló állapotot is
    elfogadja (lassú Delphi-repaint modellje)."""
    state = {"done": False, "checks": 0}

    def action(c):
        state["done"] = False

    def verify(c):
        state["checks"] += 1
        if state["checks"] >= 3:
            state["done"] = True
        return state["done"]

    result = Step("lassu", action, verify=verify, retries=1).run(ctx)
    assert result.ok
    assert state["checks"] >= 3


def test_step_on_retry_hook(ctx):
    recovered = []

    def fails_once(c):
        if not recovered:
            raise VerificationFailed("popup az útban")

    Step("hook", fails_once, retries=2,
         on_retry=lambda c: recovered.append(1)).run(ctx)
    assert recovered == [1]


def test_unexpected_exception_propagates(ctx):
    """Nem UI-jellegű hibát (bug) NEM nyelünk el retry-jal."""
    def boom(c):
        raise RuntimeError("programhiba")

    with pytest.raises(RuntimeError):
        Step("bug", boom).run(ctx)


# ── StepList-szerkesztés (a variánsok eszköze) ──

def _steps():
    return StepList([custom(n, lambda c: None) for n in ("a", "b", "c")])


def test_steplist_replace():
    new = _steps().replace("b", custom("b2", lambda c: None))
    assert new.names() == ["a", "b2", "c"]


def test_steplist_insert_and_remove():
    s = _steps().insert_after("a", custom("a1", lambda c: None))
    assert s.names() == ["a", "a1", "b", "c"]
    s = s.insert_before("c", custom("b9", lambda c: None))
    assert s.names() == ["a", "a1", "b", "b9", "c"]
    s = s.remove("a1", "b9")
    assert s.names() == ["a", "b", "c"]


def test_steplist_unknown_name_lists_valid():
    with pytest.raises(ConfigError, match="Lehetséges"):
        _steps().replace("nincs", custom("x", lambda c: None))
    with pytest.raises(ConfigError):
        _steps().remove("nincs")


def test_steplist_rejects_duplicates():
    with pytest.raises(ConfigError, match="Duplikált"):
        StepList([custom("a", lambda c: None), custom("a", lambda c: None)])


def test_steplist_edits_do_not_mutate_original():
    base = _steps()
    base.replace("b", custom("b2", lambda c: None))
    assert base.names() == ["a", "b", "c"]
