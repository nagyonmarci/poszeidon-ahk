"""Deklaratív kontroll-térképek képernyőnként.

Forrás: az AHK workflow-k `static Controls` blokkjai + controls.txt.
A kommentben mindig az eredeti (1-alapú) ClassNN szerepel — a Ctl
0-alapú indexre konvertál.

A `poszeidon validate <workflow>` parancs élő app ellen ellenőrzi,
hogy a bejegyzések feloldhatók-e.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .controls import Ctl
from .errors import ConfigError

# Ablakosztályok (lib/PoszeidonWindow.ahk)
MAIN_EXE = "Poszeidon.exe"
MAIN_TITLE_RE = ".*Poszeidon.*"
MSG_FORM = "TMessageForm"        # hiba/info popup
SAVE_DLG = "#32770"              # Mentés másként dialógus
PREVIEW = "TfrxPreviewForm"      # nyomtatási előnézet


@dataclass(frozen=True)
class Screen:
    name: str
    controls: dict[str, Ctl] = field(default_factory=dict)

    def __getattr__(self, key: str) -> Ctl:
        if key.startswith("__"):  # dunder-lookup (copy, pickle, repr) ne torzuljon
            raise AttributeError(key)
        try:
            return self.controls[key]
        except KeyError:
            raise ConfigError(
                f"Ismeretlen kontroll: {self.name}.{key}. "
                f"Lehetséges: {sorted(self.controls)}") from None

    def get(self, key: str) -> Ctl:
        return self.__getattr__(key)


# ---------------------------------------------------------------------------
# Érkeztetés (workflows/Erkeztetes.ahk)
# ---------------------------------------------------------------------------
ERKEZTETES = Screen("erkeztetes", controls={
    "radio_email":          Ctl.from_classnn("TSDARadioButton8"),
    # TODO élő appon katalogizálni (poszeidon inspect) — postai/elektronikus
    # variánsokhoz; az indexek PLACEHOLDER-ek:
    "radio_postai":         Ctl.from_classnn("TSDARadioButton7"),
    "radio_elektronikus":   Ctl.from_classnn("TSDARadioButton9"),
    "combo_beerkezes_mod":  Ctl.from_classnn("TSDAComboBox9"),
    "btn_szervezet_keres":  Ctl.from_classnn("TSDABitBtn35"),
    "edit_szervezet":       Ctl.from_classnn("TSDAEdit1"),
    "btn_szervezet_ok":     Ctl.from_classnn("TSDABitBtn7", title="Választ"),
    "btn_szervezet_close":  Ctl.from_classnn("TSDABitBtn27"),
    "combo_felhasznalo":    Ctl.from_classnn("TSDAComboBox1"),
    # FIGYELEM: a TSDAEdit1 kétszer szerepel a workflow-ban (kereső-dialógus
    # mezője ill. címzett) — az index-feloldás attól függ, melyik dialógus
    # van nyitva. A search_and_select kompozit lépés dialógus-nyitás-
    # verifikációja kezeli; ez a térkép legtörékenyebb pontja.
    "edit_cimzett":         Ctl.from_classnn("TSDAEdit1"),
    "btn_egyeb":            Ctl.from_classnn("TSDABitBtn1"),
    "btn_egyeb_open":       Ctl.from_classnn("TSDABitBtn5"),
    "chk_egyeb":            Ctl.from_classnn("TSDACheckbox1"),
    "combo_szamla":         Ctl.from_classnn("TSDAComboBox2"),
    "memo_szamla_sorszam":  Ctl.from_classnn("TSDAMemo1"),
    "btn_targy":            Ctl.from_classnn("TSDABitBtn8"),
    "chk_targy":            Ctl.from_classnn("TSDACheckbox3"),
    "btn_mentes":           Ctl.from_classnn("TSDABitBtn37", title="Mentés"),
    "btn_id_kiolvas":       Ctl.from_classnn("TSDABitBtn36"),
})

# ---------------------------------------------------------------------------
# Iktatás helyben (workflows/IktatasHelyben.ahk)
# ---------------------------------------------------------------------------
IKTATAS = Screen("iktatas", controls={
    "radio_helyben":     Ctl.from_classnn("TSDARadioButton6"),
    "radio_digitalis":   Ctl.from_classnn("TSDARadioButton2"),
    "btn_user_select":   Ctl.from_classnn("TSDABitBtn5"),   # nyitó és OK gomb is
    "combo_user":        Ctl.from_classnn("TSDAComboBox1"),
    "edit_user":         Ctl.from_classnn("TSDAEdit1"),
    "chk_uj_ugyirat":    Ctl.from_classnn("TSDACheckbox7"),
    "memo_targy":        Ctl.from_classnn("TSDAMemo2"),
    "btn_doc_select":    Ctl.from_classnn("TSDABitBtn55"),
    "combo_doc":         Ctl.from_classnn("TSDAComboBox1"),
    "btn_mentes":        Ctl.from_classnn("TSDABitBtn57"),
    "btn_iktatoszam":    Ctl.from_classnn("TSDABitBtn56"),
})

# ---------------------------------------------------------------------------
# Fedlapok (workflows/Fedlapok.ahk)
# ---------------------------------------------------------------------------
FEDLAPOK = Screen("fedlapok", controls={
    "edit_kereses":      Ctl.from_classnn("TSDAEdit3"),
    "btn_nyomtatvanyok": Ctl.from_classnn("TSDABitBtn19"),
    "combo_sablon":      Ctl.from_classnn("TSDAComboBox1"),
    "btn_kivalaszt":     Ctl.from_classnn("TSDABitBtn2"),
    "edit_mentes_nev":   Ctl.from_classnn("Edit1"),  # natív Mentés másként mező
})

FEDLAPOK_TEMPLATE = "TKELOADOIV"  # alapértelmezett fedlap-sablon

# ---------------------------------------------------------------------------
# Login dialógus — PLACEHOLDER!
# A pontos kontrollok még nincsenek katalogizálva. Kitöltés:
#   1. indítsd el a Poszeidont a login-képernyőig
#   2. futtasd: poszeidon inspect
#   3. írd át az alábbi 3 bejegyzést a valós ClassNN-ekre
# ---------------------------------------------------------------------------
LOGIN = Screen("login", controls={
    "edit_username": Ctl.from_classnn("TSDAEdit1"),                    # PLACEHOLDER
    "edit_password": Ctl.from_classnn("TSDAEdit2"),                    # PLACEHOLDER
    "btn_login":     Ctl.from_classnn("TSDABitBtn1", title="Belépés"), # PLACEHOLDER
})

SCREENS: dict[str, Screen] = {
    "erkeztetes": ERKEZTETES,
    "iktatas": IKTATAS,
    "fedlapok": FEDLAPOK,
    "login": LOGIN,
}
