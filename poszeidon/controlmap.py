"""Declarative screen control maps ported from AHK controls.txt.

All maps use Ctl.from_classnn() so the 1→0 conversion is centralized.
"""
from .controls import Ctl

# === ERKEZTETES SCREEN (main reference from erkeztetes2.py + controls.txt) ===
ERKEZTETES = {
    "radio_digitális": Ctl.from_classnn("TSDARadioButton2", comment="TSDARadioButton2 (1-based)"),
    "radio_papíralapú": Ctl.from_classnn("TSDARadioButton1"),
    "combo_beerk_mod": Ctl.from_classnn("TSDAComboBox1", comment="first TSDAComboBox"),
    "btn_szervezet_keres": Ctl.from_classnn("TSDABitBtn19", title="...", comment="from erkeztetes2.py"),
    "edit_keres": Ctl.from_classnn("TSDAEdit1", comment="search dialog edit - careful with duplicate TSDAEdit1"),
    "btn_valaszt": Ctl.from_classnn("TSDABitBtn21", title="Választ"),
    "edit_cimzett": Ctl.from_classnn("TSDAEdit4", comment="second TSDAEdit after search"),
    "btn_egyeb": Ctl.from_classnn("TSDABitBtn13", title="Egyéb"),
    "chk_egyeb": Ctl.from_classnn("TSDACheckbox1"),
    "edit_szamla": Ctl.from_classnn("TSDAEdit5"),
    "edit_targy": Ctl.from_classnn("TSDAMemo1"),
    "btn_mentes": Ctl.from_classnn("TSDABitBtn37", title="Mentés", comment="TSDABitBtn37 (1-based) → found_index=36"),
    "btn_uj": Ctl.from_classnn("TSDABitBtn1"),
}

# Placeholder maps - to be filled via `poszeidon inspect`
IKTATAS_HELYBEN = {
    "btn_iktatas": Ctl.from_classnn("TSDABitBtn5"),
    "radio_helyben": Ctl.from_classnn("TSDARadioButton2"),
    "radio_papir": Ctl.from_classnn("TSDARadioButton1"),
    "edit_ugyintezo": Ctl.from_classnn("TSDAEdit3"),
    "edit_targy": Ctl.from_classnn("TSDAMemo1"),
    "btn_mentes": Ctl.from_classnn("TSDABitBtn37", title="Mentés"),
    "btn_uj": Ctl.from_classnn("TSDABitBtn1"),
}

FEDLAPOK = {
    "btn_print": Ctl.from_classnn("TSDABitBtn15"),
    # TfrxPreviewForm and #32770 handling in later phase
}

LOGIN = {
    "edit_user": Ctl.from_classnn("TSDAEdit1"),
    "edit_pass": Ctl.from_classnn("TSDAEdit2"),
    "btn_login": Ctl.from_classnn("TSDABitBtn1", title="Belépés"),
    # PLACEHOLDER - needs real inspect on login dialog
}

SCREENS = {
    "erkeztetes": ERKEZTETES,
    "iktatas_helyben": IKTATAS_HELYBEN,
    "fedlapok": FEDLAPOK,
    "login": LOGIN,
}

# Export for workflows
__all__ = ["SCREENS", "ERKEZTETES", "IKTATAS_HELYBEN", "LOGIN"]
