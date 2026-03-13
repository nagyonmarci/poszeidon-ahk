; ====== ÉRKEZTETÉS (DOKUMENTUM BEÉRKEZÉS) WORKFLOW ======
; Beérkező dokumentumok rögzítése: szervezet keresés, címzett, számla adatok.
; Forrás: erkeztetes2.ahk

class Erkeztetes extends BaseFSM {

    ; Kontroll azonosítók
    static Controls := {
        RadioEmail:        "TSDARadioButton8",
        ComboBeerkezesMod: "TSDAComboBox9",
        BtnSzervezetKereses: "TSDABitBtn35",
        EditSzervezet:     "TSDAEdit1",
        BtnSzervezetOK:    "TSDABitBtn7",
        BtnSzervezetClose: "TSDABitBtn27",
        ComboFelhasznalo:  "TSDAComboBox1",
        EditCimzett:       "TSDAEdit1",
        BtnEgyeb:          "TSDABitBtn1",
        BtnEgyebOpen:      "TSDABitBtn5",
        CheckboxEgyeb:     "TSDACheckbox1",
        ComboSzamla:       "TSDAComboBox2",
        MemoSzamlaSorszam: "TSDAMemo1",
        BtnTargy:          "TSDABitBtn8",
        CheckboxTargy:     "TSDACheckbox3",
        BtnMentes:         "TSDABitBtn37",
        BtnIdKiolvas:      "TSDABitBtn36"
    }

    GetConfig() {
        return {
            ExcelFile: A_ScriptDir . "\data\adatok.xlsx",
            StatusCol: "F",
            DataRange: "A1:G",
            TimerPeriod: Timing.Timer,
            WorkflowName: "Erkeztetes"
        }
    }

    LoadRow(rowNum) {
        this.Row := Map(
            "BeerkezesMod",   this.Excel.GetCellValue(rowNum, 1),
            "SzervezetNev",   this.Excel.GetCellValue(rowNum, 2),
            "CimzettNev",     this.Excel.GetCellValue(rowNum, 3),
            "Szamla",         this.Excel.GetCellValue(rowNum, 4),
            "SzamlaSorszama", this.Excel.GetCellValue(rowNum, 5),
            "Felhasznalonev", this.Excel.GetCellValue(rowNum, 7)
        )
    }

    ProcessRow() {
        Poszi := PoszeidonWindow
        C := Erkeztetes.Controls

        ; 1. Rádió és beérkezés mód
        Poszi.SetChecked(C.RadioEmail, 1, Timing.Medium)
        Poszi.Choose(C.ComboBeerkezesMod, this.Row["BeerkezesMod"])

        ; 2. Szervezet keresés
        Poszi.Click(C.BtnSzervezetKereses, 800)
        Poszi.SetText(C.EditSzervezet, this.Row["SzervezetNev"])
        Poszi.SendKeys(C.EditSzervezet, "{Enter}", Timing.Search)
        Poszi.Click(C.BtnSzervezetOK, Timing.Medium)
        Poszi.Click(C.BtnSzervezetClose, 600)

        ; 3. Felhasználó kiválasztása
        try {
            cbHwnd := ControlGetHwnd(C.ComboFelhasznalo, Poszi.WinTitle)
            ControlFocus(cbHwnd, Poszi.WinTitle)
            Sleep 400
            ControlChooseString(this.Row["Felhasznalonev"], cbHwnd)
        } catch {
            Poszi.SetText(C.ComboFelhasznalo, this.Row["Felhasznalonev"])
            Poszi.SendKeys(C.ComboFelhasznalo, "{Enter}", Timing.Medium)
        }
        Sleep 400

        ; 4. Címzett
        Poszi.SetText(C.EditCimzett, this.Row["CimzettNev"])

        ; 5. Egyéb adatok (checkbox megvárása)
        Poszi.Click(C.BtnEgyeb, Timing.Short)
        Poszi.Click(C.BtnEgyebOpen, Timing.Short)

        if !Poszi.WaitForVisible(C.CheckboxEgyeb, 3000)
            throw Error("Egyéb checkbox nem jelent meg")

        Poszi.SetChecked(C.CheckboxEgyeb, 1)
        Poszi.Choose(C.ComboSzamla, this.Row["Szamla"])
        Poszi.SetText(C.MemoSzamlaSorszam, this.Row["SzamlaSorszama"])

        ; 6. Tárgy
        Poszi.Click(C.BtnTargy, Timing.Medium)
        Poszi.SetChecked(C.CheckboxTargy, 1, Timing.Medium)

        ; 7. Mentés
        Poszi.Click(C.BtnMentes, Timing.Save)

        ; 8. Popup bezárás
        Send "{Enter}"
        Sleep Timing.Medium
        Send "!{F4}"
        Sleep Timing.Popup

        ; 9. ID visszaolvasás
        idText := Poszi.GetText(C.BtnIdKiolvas)
        if (idText != "")
            this.Excel.WriteCell(this.CurrentRow, "F", idText)
    }
}
