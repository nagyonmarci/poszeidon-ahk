"""Érkeztetés — referencia-workflow variánsokkal.

A workflows/Erkeztetes.ahk ProcessRow() 1:1 portja, minden varratnál
verifikációval. A variánsok (email/postai/elektronikus) a base lépéslista
néhány soros szerkesztései — NEM másolt szkriptek.

FIGYELEM: a postai/elektronikus variánsok kontroll-különbségei
(radio_postai, radio_elektronikus, edit_ragszam) még PLACEHOLDER-ek a
controlmap-ben — élő appon katalogizálandók (poszeidon inspect), utána
itt csak a lépés-szerkesztéseket kell pontosítani.
"""

from __future__ import annotations

from .. import controlmap
from ..steps import (RowField, StepList, choose, click, close_dialogs,
                     dismiss_popup, read_into, search_and_select,
                     select_radio, set_checkbox, set_memo, set_text)
from ..workflow import Workflow

S = controlmap.ERKEZTETES


class ErkeztetesWorkflow(Workflow):
    name = "erkeztetes"
    variants = {
        "email": "Email beérkezés (az AHK-workflow viselkedése)",
        "postai": "Postai beérkezés (kontroll-diff katalogizálandó!)",
        "elektronikus": "Elektronikus beérkezés (kontroll-diff katalogizálandó!)",
    }
    screen = S
    excel_columns = {
        "A": "beerkezes_mod",
        "B": "szervezet",
        "C": "cimzett",
        "D": "szamla_tipus",
        "E": "szamla_sorszam",
        "G": "felhasznalo",
    }
    status_col = "F"
    output_cols = {"id": "F"}   # az AHK is az F-be írta az ID-t
    default_excel = "adatok.xlsx"

    def row_done_marker(self, ctx):
        return f"OK {ctx.outputs.get('id', '')}".strip()

    def base_steps(self) -> StepList:
        return StepList([
            # 1. beérkezés módja
            select_radio("radio_mod", S, "radio_email"),  # variáns-pont
            choose("beerkezes_mod", S, "combo_beerkezes_mod",
                   RowField("beerkezes_mod")),
            # 2. szervezet keresése (kompozit, ön-verifikáló dialógus)
            search_and_select("szervezet_kereses", S,
                              open_btn="btn_szervezet_keres",
                              edit="edit_szervezet",
                              value=RowField("szervezet"),
                              ok_btn="btn_szervezet_ok",
                              close_btn="btn_szervezet_close"),
            # 3. felhasználó (a Combo.choose-ban type_keys fallback van)
            choose("felhasznalo", S, "combo_felhasznalo",
                   RowField("felhasznalo")),
            # 4. címzett
            set_text("cimzett", S, "edit_cimzett", RowField("cimzett")),
            # 5. egyéb adatok — a panel-klikk verifikációja: a checkbox
            #    láthatóvá válik (a régi WaitForVisible(3000) kiváltása)
            click("egyeb_panel", S, "btn_egyeb"),
            click("egyeb_open", S, "btn_egyeb_open",
                  appears_ctl=(S, "chk_egyeb")),
            set_checkbox("chk_egyeb", S, "chk_egyeb", True),
            choose("szamla_tipus", S, "combo_szamla",
                   RowField("szamla_tipus")),
            set_memo("szamla_sorszam", S, "memo_szamla_sorszam",
                     RowField("szamla_sorszam")),
            # 6. tárgy
            click("targy_panel", S, "btn_targy"),
            set_checkbox("chk_targy", S, "chk_targy", True),
            # 7. mentés — verifikáció: megjelenik a visszaigazoló popup.
            #    retries=2, óvatosan: egy ismételt mentés-klikk valódi
            #    duplikációt okozhat a Poszeidonban!
            click("mentes", S, "btn_mentes",
                  appears=controlmap.MSG_FORM, retries=2),
            # 8. popup-zárás (a vak Enter + Alt+F4 helyett)
            dismiss_popup("popup_ok", key="{ENTER}", required=True),
            close_dialogs("popup_extra", critical=False),
            # 9. érkeztetési azonosító visszaolvasása
            read_into("id_kiolvas", S, "btn_id_kiolvas", dest="id",
                      pattern=r"\d{3,}\S*", critical=False),
        ])

    def variant_steps(self, variant, steps: StepList) -> StepList:
        if variant in (None, "email"):
            return steps  # a base ma az email-viselkedés
        if variant == "postai":
            # PÉLDA-diff — az éles különbségeket élő appon kell pontosítani:
            # papíralapú irat -> nincs email-specifikus egyéb-panel,
            # viszont van ragszám-mező.
            return (steps
                    .replace("radio_mod",
                             select_radio("radio_mod", S, "radio_postai"))
                    .remove("egyeb_panel", "egyeb_open", "chk_egyeb",
                            "szamla_tipus", "szamla_sorszam"))
        if variant == "elektronikus":
            return steps.replace(
                "radio_mod",
                select_radio("radio_mod", S, "radio_elektronikus"))
        return steps
