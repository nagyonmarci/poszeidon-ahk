# Poszeidon Automatizálás — AHK v2 Keretrendszer

Windows UI automatizálás a **Poszeidon** iratkezelő rendszerhez AutoHotkey v2.0-val. Excel fájlból olvassa az adatokat, soronként vezérli a Poszeidon ablakot, és visszaírja az eredményt (iktatószám, státusz).

## Előfeltételek

- **AutoHotkey v2.0+** — [letöltés](https://www.autohotkey.com/)
- **Windows 10/11** — AHK csak Windowson fut
- **Poszeidon.exe** — futnia kell a háttérben
- **Microsoft Excel** — COM automatizáláshoz (telepített, nem online)

## Könyvtárstruktúra

```
ahk/
  lib/                          Közös keretrendszer
    Logger.ahk                    Naplózó (fájl + tooltip)
    Timing.ahk                    Sleep/timeout konstansok
    ExcelManager.ahk              Excel COM életciklus
    PoszeidonWindow.ahk           Ablak + kontroll műveletek
    ControlHelper.ahk             Összetett műveletek (keresés, PDF)
    BaseFSM.ahk                   Állapotgép alaposztály
  workflows/                    Munkafolyamatok
    IktatasHelyben.ahk            Helyben iktatás
    Erkeztetes.ahk                Dokumentum érkeztetés
    Fedlapok.ahk                  Borítólap nyomtatás (PDF)
  run_iktatas_helyben.ahk       Belépési pontok
  run_erkeztetes.ahk
  run_fedlapok.ahk
  controls.txt                  Poszeidon kontroll ID referencia (167 elem)
  data/                         Excel adatfájlok
  logs/                         Naplófájlok (automatikusan generált)
  tools/                        Python segédeszközök (ablak-inspekció)
  legacy/                       Régi, egyesített előtti scriptek
```

## Használat

### 1. Excel előkészítése

Helyezd az Excel fájlt a `data/` könyvtárba a workflow-nak megfelelő névvel (lásd lent). Töltsd ki az adatoszlopokat, a státusz oszlopot hagyd üresen.

### 2. Poszeidon indítása

Indítsd el a Poszeidon.exe alkalmazást és navigálj a megfelelő képernyőre (iktatás, érkeztetés stb.).

### 3. Script futtatása

Dupla kattintás a megfelelő `run_*.ahk` fájlra:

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

## Munkafolyamatok

### Iktatás Helyben (`run_iktatas_helyben.ahk`)

Helyben lévő dokumentumok iktatása: rádiógomb beállítás, ügyintéző kiválasztás, tárgy megadás, tételszám kiválasztás, mentés, iktatószám visszaolvasás.

**Excel:** `data/iktatas.xlsx`

| Oszlop | Tartalom | Irány |
|--------|----------|-------|
| A | Nyomtatási név | bemenet |
| B | Tételszám szűrés típus | bemenet |
| C | Tételszám szűrés érték | bemenet |
| D | Felhasználónév típus | bemenet |
| E | Felhasználónév érték | bemenet |
| F | Irat tárgya | bemenet |
| G | Iktatószám | kimenet |
| H | Státusz (OK/hiba) | kimenet |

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

## Keretrendszer felépítés

### lib/ modulok

| Modul | Feladat |
|-------|---------|
| **Timing** | Központosított várakozási idők (200ms–3000ms) |
| **Logger** | Időbélyeges naplózás fájlba + tooltip hibajelzés |
| **ExcelManager** | Excel COM: megnyitás, bulk olvasás, írás, mentés, bezárás |
| **PoszeidonWindow** | Ablak aktiválás, kontroll műveletek (SetText, Click, Choose, WaitForControl), popup kezelés |
| **ControlHelper** | Összetett minták: SearchAndSelect, PrintToPDF, GetIktatoSzam |
| **BaseFSM** | Timer-alapú állapotgép, soronkénti feldolgozás, hibakezelés |

### Állapotgép (FSM) működése

```
INIT → CHECK_FILE → ASK_MODE → OPEN_EXCEL → ACTIVATE_MAIN
  → NEXT_ROW (ciklus) → PROCESS_ROW → [SucceedRow / FailRow]
  → NEXT_ROW → ... → DONE
```

Minden tick (~150ms) egy állapotátmenetet hajt végre. Hibánál `RecoverToMainWindow()` ESC-sorozattal visszatér a főablakhoz, és a következő sorra lép.

## Új workflow hozzáadása

### 1. Workflow osztály (`workflows/UjWorkflow.ahk`)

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

## Legacy

A régi, egyesítés előtti scriptek a `legacy/` könyvtárban találhatók referenciának:
- `iktatas_2.ahk`, `iktatas_5.ahk`, `iktatas_helyben.ahk`, `iktatas_helyben_2.ahk` — iktatás verziók
- `erkeztetes.ahk`, `erkeztetes2.ahk` — érkeztetés verziók
- `fedlapok.ahk` ... `fedlapok_4.ahk` — fedlap verziók
- `MacroRecorder.ahk` — makró rögzítő eszköz
- `teszt.ahk` — teszt script

## Python segédeszközök (`tools/`)

| Eszköz | Funkció |
|--------|---------|
| `py_inspect.py` | PyQt5 GUI: Poszeidon ablak kontroll-hierarchia böngészése |
| `ablak_struktura.py` | Ablakhierarchia JSON export (pywinauto) |
| `megfelelosseg.py` | Kontroll ID ↔ látható elem összerendelés |
| `poszi*.py` | Különböző pywinauto backend-tesztek |

## Python keretrendszer (`poszeidon/`) — kísérleti

Az AHK-réteg pywinauto-alapú utódja. Minden lépés **verify-retry-recover**
ciklusban fut: a UI-automatizálást megbízhatatlan I/O-ként kezeli.

### Telepítés (Windows célgép)

```
pip install -r requirements.txt
copy .env.example .env        # POSZEIDON_EXE, POSZEIDON_USER kitöltése
# jelszó a keyringbe (ajánlott):
python -c "import keyring; keyring.set_password('poszeidon', 'FELHASZNALONEV', 'JELSZO')"
```

### Használat

```
# lépésterv + sorok kiírása, UI-hívás nélkül (Linuxon is fut):
python -m poszeidon run erkeztetes --variant email --excel data/adatok.xlsx --dry-run

# éles futás, első próbához korlátozva:
python -m poszeidon run erkeztetes --variant email --max-rows 2

# hibás sorok újrázása / megszakadt sorok (óvatosan!):
python -m poszeidon run erkeztetes --mode retry
python -m poszeidon run erkeztetes --mode retry-inprogress

# kontroll-katalogizálás és térkép-ellenőrzés élő app ellen:
python -m poszeidon inspect --only-visible
python -m poszeidon validate erkeztetes
python -m poszeidon login-test
```

Workflow-k: `erkeztetes` (variánsok: email/postai/elektronikus),
`iktatas-helyben`, `fedlapok`.

### Felépítés

| Modul | Felelősség |
|-------|-----------|
| `backend.py` | Az EGYETLEN pywinauto-import (win32); tesztekben FakeBackend |
| `controls.py` | `Ctl.from_classnn()` (AHK 1-alapú → pywinauto 0-alapú!) + verifikáló wrapperek |
| `controlmap.py` | Deklaratív kontroll-térképek képernyőnként (forrás: AHK + controls.txt) |
| `steps.py` | Step-motor (retry+verify+screenshot) és lépésgyárak; StepList = variáns-szerkesztő |
| `workflow.py` | Sor-loop, checkpoint-sorrend (FOLYAMATBAN → OK), összegzés |
| `checkpoint.py` | openpyxl státuszoszlop + sidecar JSON journal (resume, duplikáció-őr) |
| `recovery.py` | Recovery-létra: dialógus-takarítás → kill+restart+login |
| `app.py` | Session, popupok, login, screenshot |
| `cli.py` | `run` / `inspect` / `validate` / `login-test` |

### Variáns hozzáadása

A workflow lépéslistája adat, a variáns lista-szerkesztés — nem másolt szkript:

```python
def variant_steps(self, variant, steps):
    if variant == "postai":
        return (steps
            .replace("radio_mod", select_radio("radio_mod", S, "radio_postai"))
            .remove("egyeb_panel", "egyeb_open", "chk_egyeb"))
    return steps
```

### Fontos tudnivalók

- **FOLYAMATBAN** státuszú sort a `new`/`retry` mód szándékosan kihagy:
  a sor közben szakadt meg, a rögzítés a Poszeidonban átmehetett — kézzel
  ellenőrizd, mielőtt `--mode retry-inprogress`-szel újrázod!
- A `controlmap.LOGIN` és az érkeztetés postai/elektronikus kontrolljai
  **PLACEHOLDER-ek** — élő appon katalogizálandók (`poszeidon inspect`).
- Tesztek Linuxon is futnak (pywinauto nélkül): `pytest`
- Az AHK-szkriptek változatlanul működnek; a Python-réteg melléjük települ,
  és csak igazolt paritás után váltja ki őket.
