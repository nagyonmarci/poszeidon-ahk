; ====== FEDLAPOK (BORÍTÓLAP NYOMTATÁS) WORKFLOW ======
; Iktatószám alapján borítólap keresése, sablon kiválasztása, PDF nyomtatás.
; Forrás: fedlapok_4.ahk

class Fedlapok extends BaseFSM {

    ; Kontroll azonosítók
    static Controls := {
        SearchEdit:    "TSDAEdit3",      ; Iktatószám beviteli mező
        PrintPanelBtn: "TSDABitBtn19",   ; Nyomtatványok gomb
        DocCombo:      "TSDAComboBox1",  ; Nyomtatvány választó lenyíló
        DocSelectBtn:  "TSDABitBtn2",    ; Kiválasztás/OK gomb
        SaveEdit:      "Edit1"           ; Mentés másként mező
    }

    static TemplateName := "TKELOADOIV"  ; Alapértelmezett sablon

    GetConfig() {
        return {
            ExcelFile: A_ScriptDir . "\data\m30_iktatoszamok.xlsx",
            StatusCol: "C",
            DataRange: "A1:C",
            TimerPeriod: Timing.Timer,
            WorkflowName: "Fedlapok"
        }
    }

    LoadRow(rowNum) {
        this.Row := Map(
            "Iktatoszam",  this.Excel.GetCellValue(rowNum, 1),
            "FajlUtvonal", this.Excel.GetCellValue(rowNum, 2)
        )
    }

    ProcessRow() {
        Poszi := PoszeidonWindow
        C := Fedlapok.Controls

        ; 1. Iktatószám keresése
        Poszi.SetText(C.SearchEdit, this.Row["Iktatoszam"])
        Poszi.SendKeys(C.SearchEdit, "{Enter}", Timing.Long)

        ; Hibaellenőrzés
        if WinActive(Poszi.MsgClass) {
            Send("{Esc}")
            throw Error("Iktatószám nem található: " . this.Row["Iktatoszam"])
        }

        ; 2. Nyomtatványok panel megnyitása
        Poszi.Click(C.PrintPanelBtn, 800)

        ; 3. Sablon kiválasztása
        Poszi.Choose(C.DocCombo, Fedlapok.TemplateName)
        Poszi.Click(C.DocSelectBtn, Timing.Stabilize)

        ; 4. Nyomtatás PDF-be
        ControlHelper.PrintToPDF(this.Row["FajlUtvonal"])
    }
}
