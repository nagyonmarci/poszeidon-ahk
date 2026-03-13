; ====== EXCEL KEZELŐ OSZTÁLY ======
; Excel COM életciklus: megnyitás, bulk olvasás, írás, mentés, bezárás.
; Minden workflow ezt használja az adatforráshoz.

class ExcelManager {
    xl := ""
    wb := ""
    ws := ""
    DataArray := ""
    LastRow := 0
    ExcelFile := ""
    StatusCol := ""
    DataRange := ""
    Logger := ""

    __New(excelFile, statusCol, dataRange, logger := "") {
        this.ExcelFile := excelFile
        this.StatusCol := statusCol
        this.DataRange := dataRange
        this.Logger := logger
    }

    Log(msg, level := "Info") {
        if this.Logger
            this.Logger.%level%(msg)
    }

    Open(killStale := true) {
        if (killStale) {
            this.Log("Beragadt Excel folyamatok bezárása...")
            try RunWait("taskkill /F /IM excel.exe /T", , "Hide")
            Sleep 500
        }

        if !FileExist(this.ExcelFile) {
            this.Log("Excel fájl nem található: " . this.ExcelFile, "Error")
            throw Error("Excel fájl nem található: " . this.ExcelFile)
        }

        this.xl := ComObject("Excel.Application")
        this.xl.Visible := false
        this.wb := this.xl.Workbooks.Open(this.ExcelFile)
        this.ws := this.wb.Worksheets(1)

        ; Optimalizálás
        this.xl.ScreenUpdating := false
        this.xl.Calculation := -4135  ; xlCalculationManual

        ; Utolsó sor meghatározása
        this.LastRow := this.ws.Cells(this.ws.Rows.Count, "A").End(-4162).Row

        ; Bulk adatbeolvasás
        if (this.DataRange != "") {
            this.DataArray := this.ws.Range(this.DataRange . this.LastRow).Value
        }

        this.Log("Excel megnyitva: " . this.LastRow . " sor", "Success")
        return this.LastRow
    }

    GetCellValue(row, col) {
        try {
            if (this.DataArray != "") {
                return Trim(String(this.DataArray[row, col]))
            }
            return Trim(String(this.ws.Cells(row, col).Value))
        } catch {
            return ""
        }
    }

    GetCellByName(row, colLetter) {
        try {
            return Trim(String(this.ws.Range(colLetter . row).Value))
        } catch {
            return ""
        }
    }

    IsRowEligible(row, mode, statusValue := "") {
        if (statusValue = "")
            statusValue := this.GetCellByName(row, this.StatusCol)

        if (mode = "new") {
            return (statusValue = "")
        } else {  ; retry
            return (statusValue != "OK" && statusValue != "")
        }
    }

    WriteStatus(row, status) {
        try {
            this.ws.Range(this.StatusCol . row).Value := status
        } catch Error as err {
            this.Log("Státusz írási hiba (sor " . row . "): " . err.Message, "Error")
        }
    }

    WriteCell(row, colLetter, value) {
        try {
            this.ws.Range(colLetter . row).Value := value
        } catch Error as err {
            this.Log("Cella írási hiba (" . colLetter . row . "): " . err.Message, "Error")
        }
    }

    Save() {
        try {
            this.wb.Save()
            this.Log("Excel mentve")
        } catch Error as err {
            this.Log("Excel mentési hiba: " . err.Message, "Error")
        }
    }

    Close() {
        try {
            if this.xl {
                this.xl.ScreenUpdating := true
                this.xl.Calculation := -4105  ; xlCalculationAutomatic
                if this.wb
                    this.wb.Save()
                this.xl.Quit()
            }
        } catch Error as err {
            this.Log("Excel bezárási hiba: " . err.Message, "Error")
        }
        this.xl := ""
        this.wb := ""
        this.ws := ""
    }

    AskMode() {
        result := MsgBox(
            "Igen: Csak feldolgozatlan (üres " . this.StatusCol . " oszlop) sorok.`n"
            . "Nem: Hibás sorok újrapróbálása.",
            "Indítás", 35
        )
        if (result = "Cancel")
            ExitApp
        return (result = "Yes") ? "new" : "retry"
    }
}
