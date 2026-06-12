# Poszeidon Automatizálás — Python + pywinauto Keretrendszer (Poszeidon v2)

Modern, robusztus Python alapú automatizálás a Poszeidon iratkezelő rendszerhez.

**Cél:** Az eredeti AHK v2 scriptek (`IktatasHelyben.ahk`, `Erkeztetes.ahk` stb.) lecserélése egy karbantartható, tesztelhető, recovery-vel és checkpoint-tal rendelkező keretrendszerre.

A `poszeidon/` csomag deklaratív step-eket, központi control map-et, L1-L2-L3 recovery-t és Excel checkpoint rendszert használ.

## Előfeltételek

- **Python 3.9+**
- **Windows 10/11** (pywinauto csak Windowson működik stabilan)
- **Poszeidon.exe** futnia kell a háttérben
- **Microsoft Excel** telepítve (openpyxl használatához)
- Telepítés: `pip install -r requirements.txt`

**Ajánlott:** `.env` fájl a `POSZEIDON_EXE`, `POSZEIDON_USER` és `POSZEIDON_PASSWORD` változókkal.

## Könyvtárstruktúra (frissített)

```
ahk/
  poszeidon/                    Új Python keretrendszer (2026)
    __init__.py
    app.py                      PoszeidonApp (connect/start/login/recovery)
    controls.py                 Typed BoundControl wrapper-ek (Button, Edit...)
    controlmap.py               Deklaratív kontrol térkép (ERKEZTETES, IKTATAS...)
    steps.py                    Step engine (verify + retry + appears check)
    workflow.py                 Workflow + RowContext + variant támogatás
    recovery.py                 L1-L2-L3 recovery ladder
    checkpoint.py               ExcelTable + RunJournal (idempotens futás)
    cli.py                      CLI felület (run, login-test, validate...)
    workflows/
      login.py
      iktatas_helyben.py
      erkeztetes.py
  legacy/                       Eredeti AHK v2 scriptek (referencia)
  tools/                        Régi inspect eszközök
  data/                         Excel input fájlok
  logs/                         Screenshotok + naplók
  tests/                        pytest tesztek
```

## Használat (Python keretrendszer)

### 1. Telepítés

```bash
cd ahk
pip install -r requirements.txt
cp .env.example .env
# Szerkeszd a .env fájlt a POSZEIDON_EXE és belépési adatokkal
```

### 2. Alap parancsok

```bash
# Login tesztelése
python -m poszeidon login-test

# Dry-run (nem hajt végre, csak szimulál)
python -m poszeidon run iktatas_helyben --excel data/iktatas.xlsx --dry-run

# Teljes futás (max 5 sor)
python -m poszeidon run erkeztetes --excel data/adatok.xlsx --max-rows 5 --variant email
```

### 3. Főbb jellemzők

- Automatikus recovery (popup-ok, ablak visszaállítás, hard restart)
- Checkpoint rendszer (nem dolgozza fel kétszer ugyanazt a sort)
- Screenshot készítés hibáknál
- Variant támogatás (email vs papír alapú stb.)
- Teljesen deklaratív lépésdefiníciók (`steps.py` factory-k)

| Script | Funkció |
|--------|---------|
| `run_iktatas_helyben.ahk` | Helyben iktatás |
| `run_erkeztetes.ahk` | Dokumentum érkeztetés |
| `run_fedlapok.ahk` | Borítólap PDF nyomtatás |

A script megkérdezi a feldolgozási módot:
- **Igen** — Csak feldolgozatlan (üres státusz) sorok
- **Nem** — Hibás sorok újrapróbálása
- **Mégse** — Kilépés

### 4. Futás közben

- Tooltip mutatja az aktuális sort
- **Esc** billentyű = azonnali leállítás
- Az eredmények automatikusan visszaíródnak az Excelbe ("OK" vagy hibaüzenet)
- Naplófájl a `logs/` könyvtárban

## Támogatott Munkafolyamatok (Python verzió)

### 1. Iktatás Helyben

```bash
python -m poszeidon run iktatas_helyben --excel data/iktatas.xlsx
```

**Főbb lépések:** iktatás gomb → rádiógomb (helyben/papír) → ügyintéző + tárgy → Mentés → iktatószám kiolvasás → Új

### 2. Érkeztetés

```bash
python -m poszeidon run erkeztetes --excel data/adatok.xlsx --variant email
```

**Főbb lépések:** Digitális/Papír → Szervezet keresés → Címzett → Számla adatok → Tárgy → Mentés

(A legacy AHK verziók a `legacy/` és a régi `run_*.ahk` fájlokban maradtak referenciaként.)

### Érkeztetés (`run_erkeztetes.ahk`)

Beérkező dokumentumok rögzítése: beérkezési mód, szervezet keresés, címzett, számla adatok, tárgy.

**Excel:** `data/adatok.xlsx`

| Oszlop | Tartalom | Irány |
|--------|----------|-------|
| A | Beérkezés módja | bemenet |
| B | Szervezet neve | bemenet |
| C | Címzett neve | bemenet |
| D | Számla típus | bemenet |
| E | Számla sorszáma | bemenet |
| F | Státusz / ID | kimenet |
| G | Felhasználónév | bemenet |

### Fedlapok (`run_fedlapok.ahk`)

Borítólapok nyomtatása PDF-be iktatószám alapján.

**Excel:** `data/m30_iktatoszamok.xlsx`

| Oszlop | Tartalom | Irány |
|--------|----------|-------|
| A | Iktatószám | bemenet |
| B | PDF fájl útvonala | bemenet |
| C | Státusz (OK/hiba) | kimenet |

## Keretrendszer felépítése (Python)

### Főbb komponensek

| Fájl | Felelősség |
|------|------------|
| `app.py` | `PoszeidonApp` – connect, start, login, handle_popup, screenshot |
| `controls.py` | Typed wrapper-ek (`Button.click()`, `Edit.set_text()`, `Combo.choose()`) + verifikáció |
| `controlmap.py` | Deklaratív kontrol ID-k (`Ctl.from_classnn()`) – központi igazságforrás |
| `steps.py` | `Step` engine retry-vel, polling verify-vel, appears_ctl támogatással |
| `workflow.py` | `Workflow` + `RowContext` + variáns kezelés `StepList` mutációval |
| `recovery.py` | L1 (retry), L2 (popup cleanup), L3 (hard restart + login) |
| `checkpoint.py` | `ExcelTable` + `RunJournal` – idempotens futás, FOLYAMATBAN állapot |

### Új workflow hozzáadása

1. Hozz létre `workflows/uj_workflow.py` fájlt
2. Örökölj a `Workflow`-ból, implementáld a `base_steps()`-t `click()` / `set_text()` / `read_into()` factory-kkal
3. Regisztráld a `@register` dekorátorral
4. (Opcionális) Írj `variant_steps()` metódust kis eltérésekhez

Példa:

```python
from .workflow import Workflow, register, StepList
from .steps import click, set_text

@register
class UjWorkflow(Workflow):
    name = "uj_workflow"

    def base_steps(self) -> StepList:
        return StepList([
            set_text("edit_targy", "targy", screen="iktatas_helyben"),
            click("btn_mentes", critical=True, appears=("iktatas_helyben", "btn_uj")),
            read_into("iktatoszam"),
        ])
```

```ahk
class UjWorkflow extends BaseFSM {
    static Controls := {
        ; Poszeidon kontroll ID-k (lásd controls.txt)
        Btn1: "TSDABitBtn...",
        Edit1: "TSDAEdit..."
    }

    GetConfig() {
        return {
            ExcelFile: A_ScriptDir . "\data\uj_adatok.xlsx",
            StatusCol: "D",         ; melyik oszlopba írja a státuszt
            DataRange: "A1:C",      ; bulk olvasási tartomány
            TimerPeriod: Timing.Timer,
            WorkflowName: "UjWorkflow"
        }
    }

    LoadRow(rowNum) {
        this.Row := Map(
            "Mezo1", this.Excel.GetCellValue(rowNum, 1),
            "Mezo2", this.Excel.GetCellValue(rowNum, 2)
        )
    }

    ProcessRow() {
        Poszi := PoszeidonWindow
        C := UjWorkflow.Controls

        ; Automatizálási lépések ide...
        Poszi.SetText(C.Edit1, this.Row["Mezo1"])
        Poszi.Click(C.Btn1, Timing.Save)
    }
}
```

### 2. Belépési pont (`run_uj_workflow.ahk`)

```ahk
#Requires AutoHotkey v2.0
#SingleInstance Force

#Include lib\Timing.ahk
#Include lib\Logger.ahk
#Include lib\ExcelManager.ahk
#Include lib\PoszeidonWindow.ahk
#Include lib\ControlHelper.ahk
#Include lib\BaseFSM.ahk
#Include workflows\UjWorkflow.ahk

workflow := UjWorkflow()
workflow.Start()

Esc::ExitApp
```

### 3. Kontroll ID-k azonosítása

Használd a `tools/py_inspect.py` Python GUI eszközt a Poszeidon kontrollok feltérképezéséhez, vagy a `controls.txt` referenciát.

## Fejlesztési javaslatok

### Visual AI — Képernyőfelismerés (OCR)

A Delphi TSDA kontrollok néha nem érhetők el klasszikus Win32 API-val. OCR-alapú fallback:

- **AHK ImageSearch**: Beépített funkció — gomb/ikon képét keresi a képernyőn. Hasznos, ha egy kontroll ID megváltozik de a kinézete nem.
- **Tesseract OCR**: Képernyőrészlet → szöveg konverzió. Hibakezelésnél: ha egy kontroll nem olvasható, screenshot + OCR-rel ellenőrizhető, mit mutat a képernyő.
- **Windows.Media.Ocr API**: Natív Windows OCR, Python-ból hívható (winrt csomag). Gyorsabb mint a Tesseract, magyar nyelvet is támogatja.

Megvalósítási ötlet:
```
PoszeidonWindow.GetText(control)
  → ha ControlGetText sikertelen
  → screenshot a kontroll területéről (ControlGetPos)
  → OCR a képrészletre
  → visszaadja a felismert szöveget
```

### Visual AI — Claude Vision API integráció

Claude multimodális képességeivel a Poszeidon állapota vizuálisan elemezhető:

- **Állapot-validálás**: Screenshot küldése Claude-nak: "Ez a képernyő iktatásra kész állapotban van? Melyik mezők vannak kitöltve?" — FSM döntéshozás segítése.
- **Hibadiagnózis**: Ha az FSM ismeretlen állapotba kerül (kontroll nem található, váratlan popup), screenshot + Claude elemzés → automatikus recovery stratégia.
- **Kontroll map generálás**: Új Poszeidon képernyőről screenshot → Claude azonosítja a gombokat, mezőket, checkbox-okat → generálja a Controls objektumot.
- **Regresszió-detekció**: Poszeidon frissítés után screenshot összehasonlítás a referencia képpel → Claude jelzi, ha az elrendezés megváltozott.

Architektúra:
```
AHK script
  → screenshot mentése (GDI+)
  → Python bridge hívása (Run python vision_bridge.py screenshot.png "Melyik mezők üresek?")
  → Claude Vision API válasz
  → stdout olvasása AHK-ból → döntés
```

### Egyéb javaslatok

| Javaslat | Leírás | Prioritás |
|----------|--------|-----------|
| **Kontroll validálás** | Induláskor ellenőrizze, hogy az elvárt kontrollok léteznek-e (`ControlExists` mindegyikre). Ha hiányzik, figyelmeztetés a naplóban. | Magas |
| **WaitForControl mindenhol** | Fix `Sleep` hívások cseréje `WaitForControl` polling-ra ahol lehetséges — gyorsabb és megbízhatóbb. | Magas |
| **Dry-run mód** | Parancssori kapcsoló (`/dry-run`): naplózza a műveleteket de nem hajtja végre. Teszteléshez és validáláshoz. | Közepes |
| **GUI indító** | AHK Gui ablak: workflow kiválasztás legördülőből, Excel fájl tallózás, Timing override csúszkák. | Közepes |
| **Log rotation** | Logger osztályba: induláskor törölje a 30 napnál régebbi log fájlokat. | Alacsony |
| **INI konfig** | Kontroll ID-k és timing override-ok külső `.ini` fájlból — kód módosítás nélkül állítható. | Alacsony |
| **Retry logika** | ProcessRow() kudarcánál automatikus újrapróbálás (max 2x) mielőtt hibásnak jelöli a sort. | Közepes |
| **Progress bar** | AHK Progress GUI: vizuális haladásjelző tooltip helyett. | Alacsony |

## Legacy vs Új

- **`legacy/`**: Eredeti AHK v2 szkriptek (referencia és fallback)
- **`poszeidon/`**: Új Python implementáció – ajánlott használatra (2026-tól)

A régi `run_*.ahk` fájlok továbbra is működnek, de az új rendszer sokkal robusztusabb (recovery, checkpoint, screenshotok, könnyebb tesztelés).

## Fejlesztés

```bash
# Tesztelés
python -m pytest tests/ -q

# Kontrollok vizsgálata (ha Poszeidon fut)
python -m poszeidon inspect

# CLI súgó
python -m poszeidon --help
```

**Pull request-ekhez** futtasd a teszteket és győződj meg róla, hogy a `controlmap.py` konzisztens marad.

---

**Állapot:** Teljesen működő Python keretrendszer elkészült (2026. június). Az AHK verzió legacy-ként megmarad.

| Eszköz | Funkció |
|--------|---------|
| `py_inspect.py` | PyQt5 GUI: Poszeidon ablak kontroll-hierarchia böngészése |
| `ablak_struktura.py` | Ablakhierarchia JSON export (pywinauto) |
| `megfelelosseg.py` | Kontroll ID ↔ látható elem összerendelés |
| `poszi*.py` | Különböző pywinauto backend-tesztek |
