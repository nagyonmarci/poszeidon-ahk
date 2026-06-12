"""Recovery-létra: L2 dialógus-takarítás, L3 hard restart, eszkaláció."""

import pytest

from poszeidon.controlmap import MSG_FORM
from poszeidon.errors import FatalError
from poszeidon.recovery import RecoveryManager

from conftest import FakeWindow


@pytest.fixture
def recovery(app, test_config, logger):
    return RecoveryManager(app, test_config, logger)


def test_l2_closes_message_form_with_enter(app, fake_backend, recovery):
    popup = FakeWindow(class_name=MSG_FORM, title="Hiba",
                       close_on_keys=True)
    fake_backend.add_window(popup)
    assert not app.is_at_main()

    assert recovery.to_main_window() is True
    assert popup.sent_keys == ["{ENTER}"]
    assert app.is_at_main()


def test_l2_closes_foreign_dialog(app, fake_backend, recovery):
    dialog = FakeWindow(class_name="TValamiDialog", title="Kereső")
    fake_backend.add_window(dialog)

    assert recovery.to_main_window() is True
    # ESC után még létezett -> Alt+F4 (close) zárta
    assert "{ESC}" in dialog.sent_keys
    assert dialog.present is False


def test_l2_gives_up_after_max_rounds(app, fake_backend, recovery, monkeypatch):
    class StubbornWindow(FakeWindow):
        def close_alt_f4(self):
            pass  # nem hajlandó bezáródni

    fake_backend.add_window(StubbornWindow(class_name="TMakacs"))
    assert recovery.to_main_window() is False


def test_l3_hard_restart_kills_starts_logs_in(app, fake_backend, recovery,
                                              monkeypatch):
    logins = []
    monkeypatch.setattr(app, "login", lambda: logins.append(1))

    recovery.hard_restart()
    assert fake_backend.kills == 1
    assert fake_backend.starts == 1
    assert logins == [1]


def test_l3_login_failure_is_fatal(app, fake_backend, recovery, monkeypatch):
    def bad_login():
        raise RuntimeError("rossz jelszó")

    monkeypatch.setattr(app, "login", bad_login)
    with pytest.raises(FatalError):
        recovery.hard_restart()


def test_escalation_l2_then_l3(app, fake_backend, recovery, monkeypatch):
    """Ha az L2 nem ér célba, jön az L3."""
    monkeypatch.setattr(recovery, "to_main_window", lambda: False)
    restarts = []
    monkeypatch.setattr(recovery, "hard_restart",
                        lambda: restarts.append(1))

    recovery.after_row_failure()
    assert restarts == [1]


def test_no_escalation_when_l2_succeeds(app, recovery, monkeypatch):
    monkeypatch.setattr(recovery, "to_main_window", lambda: True)
    monkeypatch.setattr(recovery, "hard_restart",
                        lambda: pytest.fail("nem kellett volna L3"))
    recovery.after_row_failure()
