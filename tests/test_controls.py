"""Tests for backend, controls and from_classnn conversion (Phase 2)."""
import pytest
from poszeidon.backend import FakeBackend, FakeWindow, FakeControl
from poszeidon.controls import Ctl, Button, Edit, Combo, create_control
from poszeidon.controlmap import ERKEZTETES, SCREENS
from poszeidon.errors import ControlNotFound, VerificationFailed


def test_from_classnn_conversion():
    """Critical: AHK 1-based → pywinauto 0-based."""
    ctl = Ctl.from_classnn("TSDABitBtn37")
    assert ctl.class_name == "TSDABitBtn"
    assert ctl.found_index == 36
    assert ctl.comment == ""

    ctl2 = Ctl.from_classnn("TSDARadioButton8", title="Papíralapú")
    assert ctl2.found_index == 7
    assert ctl2.title == "Papíralapú"


def test_fake_backend():
    backend = FakeBackend()
    win = backend.connect()
    assert isinstance(win, FakeWindow)

    ctrl = win.child_window(class_name="TSDABitBtn", found_index=36)
    assert isinstance(ctrl, FakeControl)
    ctrl.click_input()  # should not raise


def test_control_wrappers():
    backend = FakeBackend()
    win = backend.connect()
    ctl = Ctl.from_classnn("TSDAEdit4", title="Címzett")

    edit = create_control(win, ctl)
    assert isinstance(edit, Edit)

    btn = create_control(win, Ctl.from_classnn("TSDABitBtn37"))
    assert isinstance(btn, Button)


def test_controlmap_loaded():
    assert "btn_mentes" in ERKEZTETES
    assert ERKEZTETES["btn_mentes"].found_index == 36
    assert "iktatas_helyben" in SCREENS
    assert len(SCREENS) >= 4
