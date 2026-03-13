; ====== IKTATÁS HELYBEN WORKFLOW ======
; Helyben iktatás: rádiógomb, ügyintéző, checkbox, tárgy, tételszám, mentés, iktatószám visszaolvasás.
; Forrás: iktatas_helyben_2.ahk

class IktatasHelyben extends BaseFSM {

    ; Kontroll azonosítók
    static Controls := {
        RadioHelyben:    "TSDARadioButton6",  ; Helyben
        RadioDigitalis:  "TSDARadioButton2",  ; Digitális
        UserSelectBtn:   "TSDABitBtn5",       ; Ügyintéző kiválasztás / OK gomb
        UserCombo:       "TSDAComboBox1",     ; Szűrés combo
        UserEdit:        "TSDAEdit1",         ; Szűrés érték
        Checkbox:        "TSDACheckbox7",     ; Új ügyirat
        SubjectMemo:     "TSDAMemo2",         ; Irat tárgya
        DocSelectBtn:    "TSDABitBtn55",      ; Tételszám kiválasztó gomb
        DocCombo:        "TSDAComboBox1",     ; Tételszám szűrés combo
        SaveBtn:         "TSDABitBtn57",      ; Mentés
        IktatoszamBtn:   "TSDABitBtn56"       ; Iktatószám kiolvasás
    }

    GetConfig() {
        return {
            ExcelFile: A_ScriptDir . "\data\iktatas.xlsx",
            StatusCol: "H",
            DataRange: "A1:G",
            TimerPeriod: Timing.Timer,
            WorkflowName: "IktatasHelyben"
        }
    }

    LoadRow(rowNum) {
        this.Row := Map(
            "NyomtatasiNev",       this.Excel.GetCellValue(rowNum, 1),
            "SzuresTetelszamNev",  this.Excel.GetCellValue(rowNum, 2),
            "SzuresTetelszamErtek", this.Excel.GetCellValue(rowNum, 3),
            "FelhasznalonevTipus", this.Excel.GetCellValue(rowNum, 4),
            "FelhasznalonevErtek", this.Excel.GetCellValue(rowNum, 5),
            "IratTargya",          this.Excel.GetCellValue(rowNum, 6)
        )
    }

    ProcessRow() {
        Poszi := PoszeidonWindow
        C := IktatasHelyben.Controls

        ; 1. Rádiógombok
        this.Logger.Debug("Rádió: Helyben")
        if !Poszi.ControlExists(C.RadioHelyben)
            throw Error("Rádiógomb nem található: " . C.RadioHelyben)

        SetControlDelay -1
        ControlFocus(C.RadioHelyben, Poszi.WinTitle)
        Sleep 300
        Poszi.Click(C.RadioHelyben, Timing.Radio)

        this.Logger.Debug("Rádió: Digitális")
        if !Poszi.ControlExists(C.RadioDigitalis)
            throw Error("Rádiógomb nem található: " . C.RadioDigitalis)

        ControlFocus(C.RadioDigitalis, Poszi.WinTitle)
        Sleep 300
        Poszi.Click(C.RadioDigitalis, Timing.Radio)

        ; 2. Ügyintéző kiválasztása
        this.Logger.Debug("Ügyintéző kiválasztása")
        ControlHelper.SearchAndSelect(
            C.UserSelectBtn,
            C.UserCombo,
            this.Row["FelhasznalonevTipus"],
            C.UserEdit,
            this.Row["FelhasznalonevErtek"],
            C.UserSelectBtn  ; OK gomb ugyanaz
        )

        ; 3. Checkbox
        this.Logger.Debug("Checkbox: Új ügyirat")
        if Poszi.ControlExists(C.Checkbox) {
            try {
                checked := ControlGetChecked(C.Checkbox, Poszi.WinTitle)
                if !checked {
                    ControlSetChecked(1, C.Checkbox, Poszi.WinTitle)
                    Sleep Timing.Stabilize
                }
            } catch Error as err {
                this.Logger.Error("Checkbox hiba: " . err.Message)
            }
        }

        ; 4. Irat tárgya
        this.Logger.Debug("Irat tárgya")
        Poszi.SetText(C.SubjectMemo, this.Row["IratTargya"], Timing.Long)

        ; 5. Tételszám kiválasztása
        this.Logger.Debug("Tételszám kiválasztása")
        ControlHelper.SearchAndSelect(
            C.DocSelectBtn,
            C.DocCombo,
            this.Row["SzuresTetelszamNev"],
            C.UserEdit,
            this.Row["SzuresTetelszamErtek"],
            C.UserSelectBtn
        )

        ; 6. Mentés
        this.Logger.Debug("Mentés")
        Poszi.Click(C.SaveBtn, Timing.Save)

        ; 7. Popup bezárás
        Sleep Timing.Popup
        Send "!{F4}"
        Sleep Timing.Save

        ; 8. Vissza a főablakhoz
        this.Logger.Debug("Főablak aktiválás")
        PoszeidonWindow.EnsureActive(12)
        Sleep 4000  ; Stabilizálás

        ; 9. Iktatószám visszaolvasás
        this.Logger.Debug("Iktatószám keresés")
        iktatoSzam := ControlHelper.GetIktatoSzam(C.IktatoszamBtn)
        this.Logger.Variable("IktatoSzam", iktatoSzam)
        if (iktatoSzam != "")
            this.Excel.WriteCell(this.CurrentRow, "G", iktatoSzam)

        SetControlDelay 100
    }
}
