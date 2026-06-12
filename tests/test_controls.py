"""Ctl.from_classnn (off-by-one!) + típusos wrapperek verify-viselkedése."""

import pytest

from poszeidon.controls import (Checkbox, Combo, Ctl, Edit, Radio,
                                wrapper_for)
from poszeidon.errors import ConfigError, ControlNotFound, VerificationFailed

from conftest import FAST_TIMEOUTS, FakeControl, FakeWindow


def make_bound(cls, ctl, window, logger=None):
    import logging
    return cls(ctl, window, FAST_TIMEOUTS,
               logger or logging.getLogger("test"))


# ── A KRITIKUS konverzió: AHK 1-alapú -> pywinauto 0-alapú ──

def test_from_classnn_off_by_one():
    c = Ctl.from_classnn("TSDABitBtn35")
    assert c.class_name == "TSDABitBtn"
    assert c.index == 34
    assert c.classnn() == "TSDABitBtn35"


def test_from_classnn_mentes_gomb():
    # tools/erkeztetes2.py-ben bizonyított: TSDABitBtn37 == found_index 36
    c = Ctl.from_classnn("TSDABitBtn37", title="Mentés")
    assert c.index == 36
    assert c.title == "Mentés"


def test_from_classnn_invalid():
    with pytest.raises(ConfigError):
        Ctl.from_classnn("TSDABitBtn")  # nincs szám
    with pytest.raises(ConfigError):
        Ctl.from_classnn("TSDABitBtn0")  # 1-alapú!


def test_wrapper_for_prefixes():
    assert wrapper_for(Ctl("TSDARadioButton", 0)) is Radio
    assert wrapper_for(Ctl("TSDACheckbox", 0)) is Checkbox
    assert wrapper_for(Ctl("TSDAComboBox", 0)) is Combo
    assert wrapper_for(Ctl("TSDAEdit", 0)) is Edit


# ── Wrapper-verifikációk ──

def test_edit_set_text_verifies_readback():
    win = FakeWindow(controls=[FakeControl("TSDAEdit", text="")])
    edit = make_bound(Edit, Ctl("TSDAEdit", 0), win)
    edit.set_text("Cég Kft")
    assert win.controls[0].text == "Cég Kft"


def test_edit_set_text_raises_on_mismatch():
    win = FakeWindow(controls=[FakeControl("TSDAEdit", stubborn=True)])
    edit = make_bound(Edit, Ctl("TSDAEdit", 0), win)
    with pytest.raises(VerificationFailed):
        edit.set_text("nem megy be")


def test_combo_choose_falls_back_to_type_keys():
    ctl = FakeControl("TSDAComboBox", select_raises=True)
    win = FakeWindow(controls=[ctl])
    combo = make_bound(Combo, Ctl("TSDAComboBox", 0), win)
    combo.choose("Email")
    assert ctl.text == "Email"
    assert ctl.typed == ["Email{ENTER}"]


def test_radio_idempotent():
    ctl = FakeControl("TSDARadioButton", checked=True)
    win = FakeWindow(controls=[ctl])
    radio = make_bound(Radio, Ctl("TSDARadioButton", 0), win)
    radio.select()
    assert ctl.clicks == 0  # már ki volt választva -> nem kattint


def test_radio_select_verifies():
    # A klikk nem állítja be a checked-et -> verifikációs hiba
    ctl = FakeControl("TSDARadioButton", checked=False)
    win = FakeWindow(controls=[ctl])
    radio = make_bound(Radio, Ctl("TSDARadioButton", 0), win)
    with pytest.raises(VerificationFailed):
        radio.select()


def test_checkbox_idempotent_and_verifying():
    ctl = FakeControl("TSDACheckbox", checked=False)
    win = FakeWindow(controls=[ctl])
    chk = make_bound(Checkbox, Ctl("TSDACheckbox", 0), win)
    chk.set(True)
    assert ctl.checked is True
    chk.set(True)  # idempotens: nem hibázik, nem csinál semmit


def test_missing_control_raises_controlnotfound():
    win = FakeWindow(controls=[])
    edit = make_bound(Edit, Ctl("TSDAEdit", 5), win)
    with pytest.raises(ControlNotFound):
        edit.set_text("x")


def test_title_based_resolution():
    save = FakeControl("TSDABitBtn", title="Mentés")
    win = FakeWindow(controls=[FakeControl("TSDABitBtn", title="Egyéb"), save])
    from poszeidon.controls import Button
    btn = make_bound(Button, Ctl("TSDABitBtn", 36, title="Mentés"), win)
    btn.click()
    assert save.clicks == 1
