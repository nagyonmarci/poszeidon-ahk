"""Excel I/O az agent és az AHK workflow közötti fájl-alapú handshake-hez.

Bemenet: a task payloadjából egyetlen sort írunk a workflow által várt Excel
fájlba (GetConfig().ExcelFile útvonalra), az input_schema (oszlopbetű -> mező)
szerint. A státusz oszlopot üresen hagyjuk, hogy az AHK "new" módban feldolgozza.

Kimenet: futás után openpyxl read-only módban olvassuk vissza a státusz oszlopot
és az output_schema oszlopait — NEM COM-mal, hogy ne küzdjünk az AHK Excel
életciklusával.
"""
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.utils import column_index_from_string

# Egysoros taskoknál mindig az 1. sorba írunk (a workflow DataRange "A1:..").
TARGET_ROW = 1


def materialize_input(dest_path, payload, input_schema, template_path=None):
    """Létrehozza/felülírja a cél Excelt egyetlen, payloadból töltött sorral.

    dest_path:     abszolút útvonal (REPO_DIR / excel_filename).
    payload:       {mezőnév: érték} (a Directus task payloadja).
    input_schema:  {oszlopbetű: mezőnév}.
    template_path: opcionális üres sablon (ha None, üres munkafüzetet hozunk létre).
    """
    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if template_path and Path(template_path).exists():
        wb = load_workbook(template_path)
    else:
        wb = Workbook()
    ws = wb.active

    for col_letter, field_name in input_schema.items():
        value = payload.get(field_name, "")
        ws[f"{col_letter}{TARGET_ROW}"] = value

    wb.save(dest)
    return dest


def read_result(src_path, status_col, output_schema):
    """Visszaolvassa a státuszt és az output mezőket a feldolgozott Excelből.

    Visszaad: {"status": <státusz cella>, "outputs": {mező: érték}}.
    """
    src = Path(src_path)
    result = {"status": "", "outputs": {}}
    if not src.exists():
        return result

    wb = load_workbook(src, read_only=True, data_only=True)
    ws = wb.active

    def cell(col_letter):
        c = ws.cell(row=TARGET_ROW, column=column_index_from_string(col_letter))
        return "" if c.value is None else str(c.value).strip()

    result["status"] = cell(status_col)
    for col_letter, field_name in (output_schema or {}).items():
        result["outputs"][field_name] = cell(col_letter)

    wb.close()
    return result
