"""Iktatás helyben — a workflows/IktatasHelyben.ahk portja.

Lépéssor: rádiógombok -> ügyintéző-kereső -> új ügyirat checkbox ->
irat tárgya -> tételszám-kereső -> mentés -> popup -> iktatószám.
"""

from __future__ import annotations

from .. import controlmap
from ..controls import Button
from ..steps import (RowField, StepList, close_dialogs, custom, read_into,
                     search_and_select, select_radio, set_checkbox, set_memo)
from ..workflow import Workflow

S = controlmap.IKTATAS


def _mentes_klikk(ctx):
    ctx.app.control(S, "btn_mentes", Button).click()


def _popup_vagy_dialogus(ctx) -> bool:
    # Az AHK a mentés után Alt+F4-gyel zárt egy ablakot — a mentés
    # bizonyítéka, hogy popup VAGY új dialógus jelent meg a főablak felett.
    return (ctx.app.active_popup() is not None
            or bool(ctx.app.list_dialogs_above_main()))


class IktatasHelybenWorkflow(Workflow):
    name = "iktatas-helyben"
    screen = S
    excel_columns = {
        "A": "nyomtatasi_nev",
        "B": "tetelszam_nev",
        "C": "tetelszam_ertek",
        "D": "felhasznalo_tipus",
        "E": "felhasznalo_ertek",
        "F": "irat_targya",
    }
    status_col = "H"
    output_cols = {"iktatoszam": "G"}
    default_excel = "iktatas.xlsx"

    def row_done_marker(self, ctx):
        szam = ctx.outputs.get("iktatoszam", "")
        return f"OK {szam}".strip()

    def base_steps(self) -> StepList:
        return StepList([
            # 1. rádiógombok (az AHK Timing.Radio=1500ms helyett a Radio
            #    wrapper pollozva verifikálja az átváltást)
            select_radio("radio_helyben", S, "radio_helyben"),
            select_radio("radio_digitalis", S, "radio_digitalis"),
            # 2. ügyintéző kiválasztása (nyitó- és OK-gomb ugyanaz)
            search_and_select("ugyintezo", S,
                              open_btn="btn_user_select",
                              combo="combo_user",
                              combo_value=RowField("felhasznalo_tipus"),
                              edit="edit_user",
                              value=RowField("felhasznalo_ertek"),
                              ok_btn="btn_user_select"),
            # 3. új ügyirat checkbox (idempotens: csak ha nincs bepipálva)
            set_checkbox("uj_ugyirat", S, "chk_uj_ugyirat", True,
                         critical=False),
            # 4. irat tárgya
            set_memo("irat_targya", S, "memo_targy", RowField("irat_targya")),
            # 5. tételszám kiválasztása
            search_and_select("tetelszam", S,
                              open_btn="btn_doc_select",
                              combo="combo_doc",
                              combo_value=RowField("tetelszam_nev"),
                              edit="edit_user",
                              value=RowField("tetelszam_ertek"),
                              ok_btn="btn_user_select"),
            # 6. mentés — retries=2: ismételt mentés-klikk duplikált
            #    iktatást okozhat!
            custom("mentes", fn=_mentes_klikk, verify=_popup_vagy_dialogus,
                   retries=2),
            # 7. popup-zárás (az AHK Alt+F4-e)
            close_dialogs("popup_zaras", critical=False),
            # 8. iktatószám visszaolvasása (minta: 2024/001 vagy 4+ számjegy)
            read_into("iktatoszam", S, "btn_iktatoszam", dest="iktatoszam",
                      pattern=r"\d{4,}(/\d+)?", critical=False),
        ])
