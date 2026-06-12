"""Fedlapok (borítólap PDF-nyomtatás) — a workflows/Fedlapok.ahk portja.

Lépéssor: iktatószám-keresés -> hibapopup-ellenőrzés -> nyomtatványok
panel -> sablon -> PDF-nyomtatás (Print + Mentés másként + preview).
"""

from __future__ import annotations

from .. import controlmap
from ..controls import Edit, _poll
from ..errors import VerificationFailed
from ..steps import (RowField, StepList, choose, click, custom,
                     print_to_pdf)
from ..workflow import Workflow

S = controlmap.FEDLAPOK


def _kereses(ctx):
    edit = ctx.app.control(S, "edit_kereses", Edit)
    edit.set_text(ctx.row["iktatoszam"])
    edit.send_keys("{ENTER}")


def _nincs_hibapopup(ctx) -> bool:
    # Az AHK: ha TMessageForm jelenik meg -> az iktatószám nem található.
    # Rövid ideig várunk rá, mert a hibaablak késve is felugorhat.
    if _poll(lambda: ctx.app.active_popup() is not None,
             timeout=2.0, interval=0.2):
        popup = ctx.app.active_popup()
        if popup is not None:
            popup.send_keys("{ESC}")
        raise VerificationFailed(
            f"Iktatószám nem található: {ctx.row['iktatoszam']}")
    return True


class FedlapokWorkflow(Workflow):
    name = "fedlapok"
    screen = S
    excel_columns = {
        "A": "iktatoszam",
        "B": "fajl_utvonal",
    }
    status_col = "C"
    output_cols = {}
    default_excel = "m30_iktatoszamok.xlsx"

    def base_steps(self) -> StepList:
        return StepList([
            # 1. keresés iktatószámra; a verify hibapopup esetén dob —
            #    az ilyen sor nem retry-zható végtelenségig (retries=1)
            custom("kereses", fn=_kereses, verify=_nincs_hibapopup,
                   retries=1),
            # 2. nyomtatványok panel
            click("nyomtatvanyok_panel", S, "btn_nyomtatvanyok"),
            # 3. sablon kiválasztása
            choose("sablon", S, "combo_sablon", controlmap.FEDLAPOK_TEMPLATE),
            click("sablon_ok", S, "btn_kivalaszt"),
            # 4. nyomtatás PDF-be (Ctrl+P -> Print -> Mentés másként -> preview)
            print_to_pdf("pdf_nyomtatas", RowField("fajl_utvonal"),
                         retries=1),
        ])
