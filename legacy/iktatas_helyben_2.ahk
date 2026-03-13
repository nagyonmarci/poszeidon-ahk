#Requires AutoHotkey v2.0
#SingleInstance Force

; ====== LOGGER OSZTÁLY ======
class Logger {
    LogFile := ""
    StartTime := 0
    ShowTooltip := true
    __New() {
        this.LogFile := A_ScriptDir . "\\debug_" . Format("{:04d}{:02d}{:02d}_{:02d}{:02d}{:02d}", A_Year, A_Mon, A_MDay, A_Hour, A_Min, A_Sec) . ".log"
        this.StartTime := A_TickCount
        this.WriteHeader()
    }
    WriteHeader() {
        header := "========================================`n"
        header .= "AutoHotkey v2.0 Debug Log`n"
        header .= "========================================`n"
        header .= "Script: " . A_ScriptName . "`n"
        header .= "Started: " . Format("{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}", A_Year, A_Mon, A_MDay, A_Hour, A_Min, A_Sec) . "`n"
        header .= "========================================`n`n"
        FileAppend header, this.LogFile
    }
    GetTimestamp() {
        return Format("{:02d}:{:02d}:{:02d}", A_Hour, A_Min, A_Sec)
    }
    GetElapsed() {
        elapsed := A_TickCount - this.StartTime
        sec := Mod(elapsed // 1000, 60)
        min := (elapsed // 1000) // 60
        ms := Mod(elapsed, 1000)
        return Format("[+{:02d}:{:02d}.{:03d}]", min, sec, ms)
    }
    Log(message, level := "INFO") {
        timestamp := this.GetTimestamp()
        elapsed := this.GetElapsed()
        levelTag := Format("[{:-8}]", level)
        fullMessage := timestamp . " " . elapsed . " " . levelTag . " " . message
        FileAppend fullMessage . "`n", this.LogFile
        if (this.ShowTooltip && (level = "ERROR" || level = "OK")) {
            ToolTip fullMessage
            SetTimer(() => ToolTip(), 2000)
        }
    }
    Info(message) {
        this.Log(message, "INFO")
    }
    Debug(message) {
        this.Log(message, "DEBUG")
    }
    Success(message) {
        this.Log(message, "OK")
    }
    Error(message) {
        this.Log(message, "ERROR")
    }
    Step(stepNum, description) {
        separator := "────────────────────────────────────────"
        this.Log(separator, "STEP")
        this.Log("STEP " . stepNum . ": " . description, "STEP")
        this.Log(separator, "STEP")
    }
    Variable(varName, varValue) {
        msg := varName . " = " . String(varValue)
        this.Log(msg, "VAR")
    }
    GetLogFile() {
        return this.LogFile
    }
}

; ====== KONTROLL ELLENŐRZŐ FÜGGVÉNY ======
ControlExist(control, winTitle) {
    try {
        hwnd := ControlGetHwnd(control, winTitle)
        return (hwnd != "" && hwnd != 0)
    } catch {
        return false
    }
}

; ====== IKATÓSZÁM KERESŐ FÜGGVÉNY ======
GetIktatoSzam(winTitle) {
    ; Először próbálja a BitBtn56-ot
    try {
        return Trim(ControlGetText("TSDABitBtn56", winTitle))
    } catch {
        debugLog.Debug("BitBtn56 NEM olvasható, keresés...")
    }
    
    ; Dinamikus keresés számokkal rendelkező kontrollokban
    possibleControls := ["TSDAEdit*", "Edit*", "TDMSListerEdit*", "TSDARegDateEditor*", "TMaskEdit*"]
    for ctrlPattern in possibleControls {
        for ctrl in WinGetControls(winTitle, ctrlPattern) {
            try {
                text := ControlGetText(ctrl, winTitle)
                if RegExMatch(text, "i)\\b\\d{4,}\\b") || RegExMatch(text, "i)\\d{4,}/\\d+") {
                    return Trim(text)
                }
            }
        }
    }
    return ""
}

; ====== LOGGER INICIALIZÁLÁSA ======
global debugLog := Logger()

; === KONFIGURÁCIÓ ÉS VEZÉRLŐK ===
global CONTROLS := {
    RadioBtn: "TSDARadioButton6", ; Helyben
    RadioBtnType: "TSDARadioButton2", ; Digitális
    UserSelectBtn: "TSDABitBtn5",
    UserOKBtn: "TSDABitBtn5",
    UserCombo: "TSDAComboBox1",
    UserEdit: "TSDAEdit1",
    CheckBox: "TSDACheckbox7",
    SubjectMemo: "TSDAMemo2",
    DocSelectBtn: "TSDABitBtn55",
    DocCombo: "TSDAComboBox1",
    SaveBtn: "TSDABitBtn57"
}
global WIN := {
    Main: "ahk_exe Poszeidon.exe",
    Msg: "ahk_class TMessageForm",
    Save: "ahk_class #32770",
    Preview: "ahk_class TfrxPreviewForm"
}

; ====== STATE MACHINE ======
class IktatasFSM {
    __New() {
        this.state := "INIT"
        this.timerPeriod := 150  ; ms/tick - lassabb a stabilabb UI-hoz

        this.SuccessCount := 0
        this.ErrorCount := 0

        this.ExcelFile := A_ScriptDir . "\\iktatas.xlsx"
        this.Valasztas := ""
        this.LastRow := 0
        this.CurrentRow := 0

        this.xl := unset
        this.wb := unset
        this.ws := unset
        this.DataArray := ""

        this.Row := Map()
        this.popupTries := 0
    }

    WaitForControl(ctrlName, hwnd, timeoutMs := 3000) {
        start := A_TickCount
        
        while (A_TickCount - start < timeoutMs) {
            if ControlExist(ctrlName, "ahk_id " hwnd)
                return true
            Sleep 50
        }
        return false
    }

    Start() {
        debugLog.Step(1, "FSM Script indítása")
        debugLog.Info("State Machine inicializálása...")
        SetControlDelay 100
        SetWorkingDir A_ScriptDir
        CoordMode "Mouse", "Screen"
        SendMode "Input"
        OnExit(ObjBindMethod(this, "ExitHandler"))
        SetTimer(ObjBindMethod(this, "Tick"), this.timerPeriod)
    }

    Tick() {
        try {
            Switch this.state {
                Case "INIT":
                    debugLog.Info("Beragadt Excel folyamatok bezárása...")
                    RunWait("taskkill /F /IM excel.exe /T", , "Hide")
                    Sleep 500
                    debugLog.Success("Excel bezárva")
                    this.state := "CHECK_FILE"

                Case "CHECK_FILE":
                    debugLog.Step(2, "Excel fájl keresése")
                    if !FileExist(this.ExcelFile) {
                        debugLog.Error("Az iktatas.xlsx fájl nem található: " . this.ExcelFile)
                        MsgBox "Az Excel fájl nem található!", "Hiba", 16
                        ExitApp
                    }
                    debugLog.Success("Excel fájl megtalálva")
                    debugLog.Variable("ExcelFile", this.ExcelFile)
                    this.state := "ASK_MODE"

                Case "ASK_MODE":
                    debugLog.Step(3, "Feldolgozási mód kiválasztása")
                    this.Valasztas := MsgBox(
                        "Igen: Csak feldolgozatlan (üres H oszlop) sorok.`nNem: Hibás sorok újrapróbálása.", 
                        "Indítás", 35
                    )
                    if (this.Valasztas = "Cancel") {
                        debugLog.Info("Felhasználó által megszakított")
                        ExitApp
                    }
                    debugLog.Info("Kiválasztott mód: " . (this.Valasztas = "Yes" ? "Feldolgozatlan sorok" : "Hibás sorok"))
                    this.state := "OPEN_EXCEL"

                Case "OPEN_EXCEL":
                    debugLog.Step(4, "Excel fájl megnyitása")
                    this.xl := ComObject("Excel.Application")
                    this.xl.Visible := false
                    this.wb := this.xl.Workbooks.Open(this.ExcelFile)
                    this.ws := this.wb.Worksheets(1)
                    this.xl.ScreenUpdating := false
                    this.xl.Calculation := -4135
                    this.LastRow := this.ws.Cells(this.ws.Rows.Count, "A").End(-4162).Row
                    this.DataArray := this.ws.Range("A1:G" . this.LastRow).Value
                    debugLog.Info("Sorok száma: " . this.LastRow)
                    debugLog.Success("Excel megnyitva")
                    this.state := "ACTIVATE_MAIN"

                Case "ACTIVATE_MAIN":
                    debugLog.Step(5, "Poszeidon ablak aktiválása")
                    WinActivate WIN.Main
                    if !WinWaitActive(WIN.Main, , 10) {
                        debugLog.Error("Poszeidon ablak nem aktiválható")
                        MsgBox "A Poszeidon ablak nem nyitható meg!", "Hiba"
                        ExitApp
                    }
                    Sleep 2000
                    debugLog.Success("Poszeidon ablak aktív")
                    debugLog.Debug("Elérhető kontrollok:")
                    for ctrl in WinGetControls(WIN.Main) {
                        debugLog.Debug("   " . ctrl)
                    }
                    this.CurrentRow := 0
                    this.state := "NEXT_ROW"

                Case "NEXT_ROW":
                    this.CurrentRow += 1
                    if (this.CurrentRow > this.LastRow) {
                        this.state := "DONE"
                        return
                    }
                    debugLog.Debug("SOR " . this.CurrentRow . " feldolgozása...")
                    
                    if !this.LoadRowIfEligible() {
                        ; Nem feldolgozható → lépj tovább
                        return
                    }
                    ToolTip "Feldolgozás: " . this.CurrentRow . " / " . this.LastRow . "`nNév: " . this.Row["NyomtatasiNev"]
                    debugLog.Debug("  → SOR " . this.CurrentRow . ": " . this.Row["NyomtatasiNev"])
                    
                    WinActivate WIN.Main
                    WinWaitActive WIN.Main, , 5
                    this.state := "STEP_RADIO1"

                Case "STEP_RADIO1":
                    debugLog.Debug("  → Rádió gomb: " . CONTROLS.RadioBtn)
                    if !ControlExist(CONTROLS.RadioBtn, WIN.Main) {
                        this.FailRow("Rádiógomb hiba")
                        this.state := "NEXT_ROW"
                        return
                    }
                    SetControlDelay -1
                    ControlFocus CONTROLS.RadioBtn, WIN.Main
                    Sleep 300
                    ControlClick CONTROLS.RadioBtn, WIN.Main, , , , "NA"
                    Sleep 1500
                    debugLog.Debug("  → Rádió OK")
                    this.state := "STEP_RADIO2"

                Case "STEP_RADIO2":
                    debugLog.Debug("  → Rádió gomb: " . CONTROLS.RadioBtnType)
                    if !ControlExist(CONTROLS.RadioBtnType, WIN.Main) {
                        this.FailRow("Rádiógomb hiba")
                        this.state := "NEXT_ROW"
                        return
                    }
                    SetControlDelay -1
                    ControlFocus CONTROLS.RadioBtnType, WIN.Main
                    Sleep 300
                    ControlClick CONTROLS.RadioBtnType, WIN.Main, , , , "NA"
                    Sleep 1500
                    debugLog.Debug("  → Rádió OK")
                    this.state := "STEP_USER_OPEN"

                Case "STEP_USER_OPEN":
                    debugLog.Debug("  → Ügyintéző: " . CONTROLS.UserSelectBtn)
                    ControlClick CONTROLS.UserSelectBtn, WIN.Main, , , , "NA"
                    Sleep 1000
                    this.state := "STEP_USER_PICK"

                Case "STEP_USER_PICK":
                    ControlFocus CONTROLS.UserCombo, WIN.Main
                    Sleep 300
                    ControlChooseString this.Row["FelhasznalonevTipus"], CONTROLS.UserCombo, WIN.Main
                    Sleep 800
                    this.state := "STEP_USER_SET"

                Case "STEP_USER_SET":
                    ControlFocus CONTROLS.UserEdit, WIN.Main
                    ControlSetText this.Row["FelhasznlaonevErtek"], CONTROLS.UserEdit, WIN.Main
                    ControlSend "{Enter}", CONTROLS.UserEdit, WIN.Main
                    Sleep 800
                    this.state := "STEP_USER_OK"

                Case "STEP_USER_OK":
                    ControlClick CONTROLS.UserOKBtn, WIN.Main, , , , "NA"
                    Sleep 2000
                    debugLog.Debug("  → Ügyintéző OK")
                    this.state := "STEP_CHECKBOX"

                Case "STEP_CHECKBOX":
                    debugLog.Debug("  → Checkbox: " . CONTROLS.CheckBox)
                    if ControlExist(CONTROLS.CheckBox, WIN.Main) {
                        try {
                            checked := ControlGetChecked(CONTROLS.CheckBox, WIN.Main)
                            debugLog.Variable("CheckboxBefore", checked)
                            if !checked {
                                ControlSetChecked 1, CONTROLS.CheckBox, WIN.Main
                                Sleep 2000
                            }
                            if ControlExist(CONTROLS.CheckBox, WIN.Main) {
                                checkedAfter := ControlGetChecked(CONTROLS.CheckBox, WIN.Main)
                                debugLog.Variable("CheckboxAfter", checkedAfter)
                            }
                        } catch Error as err {
                            debugLog.Error("Checkbox hiba: " . err.Message)
                        }
                    }
                    this.state := "STEP_SUBJECT"

                Case "STEP_SUBJECT":
                    debugLog.Debug("  → Irat tárgya")
                    ControlFocus CONTROLS.SubjectMemo, WIN.Main
                    ControlSetText this.Row["IratTargya"], CONTROLS.SubjectMemo, WIN.Main
                    Sleep 1000
                    this.state := "STEP_DOC_OPEN"

                Case "STEP_DOC_OPEN":
                    debugLog.Debug("  → Tételszám")

                    ControlClick CONTROLS.DocSelectBtn, WIN.Main, , , , "NA"
                    Sleep 800
                    this.state := "STEP_DOC_PICK"

                Case "STEP_DOC_PICK":
                    ControlFocus CONTROLS.DocCombo, WIN.Main
                    ControlChooseString this.Row["SzuresTetelszamNev"], CONTROLS.DocCombo, WIN.Main
                    Sleep 800
                    this.state := "STEP_DOC_SET"

                Case "STEP_DOC_SET":
                    ControlFocus CONTROLS.UserEdit, WIN.Main
                    ControlSetText this.Row["SzuresTetelszamErtek"], CONTROLS.UserEdit, WIN.Main
                    ControlSend "{Enter}", CONTROLS.UserEdit, WIN.Main
                    Sleep 2000
                    this.state := "STEP_DOC_OK"

                Case "STEP_DOC_OK":
                    ControlClick CONTROLS.UserSelectBtn, WIN.Main, , , , "NA"
                    Sleep 2000
                    this.state := "STEP_SAVE"

                Case "STEP_SAVE":
                    debugLog.Debug("  → Mentés")
                    ControlClick CONTROLS.SaveBtn, WIN.Main, , , , "NA"
                    Sleep 3000  ; Kis várás a mentésre
                    this.popupTries := 0
                    this.state := "POPUP_WAIT"

                Case "POPUP_WAIT":
                        Sleep 1000
                        Send "!{F4}"
                        Sleep 3000
                    debugLog.Debug("  → Minden popup bezárva")
                    this.state := "BACK_TO_MAIN"

                Case "BACK_TO_MAIN":
                    debugLog.Debug("  → Main ablak aktiválás")
                    WinActivate WIN.Main
                    if !WinWaitActive(WIN.Main, , 12) {
                        debugLog.Error("  → Main NEM aktiválódott!")
                        this.FailRow("Main aktiválás hiba")
                        this.state := "NEXT_ROW"
                        return
                    }
                    Sleep 4000  ; Stabilizálás
                    this.state := "READ_NUMBER"

                Case "READ_NUMBER":
                    debugLog.Debug("  → Iktatószám keresés")
                    if WinActive(WIN.Main) {
                        IktatoSzam := GetIktatoSzam(WIN.Main)
                        debugLog.Variable("IktatoSzam", IktatoSzam)
                        if (IktatoSzam != "") {
                            this.ws.Range("G" . this.CurrentRow).Value := IktatoSzam
                        }
                    }
                    this.ws.Range("H" . this.CurrentRow).Value := "OK"
                    debugLog.Success("SOR " . this.CurrentRow . ": OK")
                    this.SuccessCount++
                    try {
                        this.wb.Save()
                        debugLog.Debug("  → Excel mentve (sor " . this.CurrentRow . ")")
                    } catch Error as saveErr {
                        debugLog.Error("  → Excel mentési hiba: " . saveErr.Message)
                    }
                    Sleep 2000
                    this.state := "NEXT_ROW"

                Case "DONE":
                    ToolTip
                    debugLog.Step(7, "KÉSZ")
                    debugLog.Success("Sikeres: " . this.SuccessCount . " | Hibás: " . this.ErrorCount)
                    MsgBox "Kész!`nOK: " . this.SuccessCount . "`nHiba: " . this.ErrorCount . "`nLog: " . debugLog.GetLogFile()
                    ExitApp

                Default:
                    throw Error("Ismeretlen state: " . this.state)
            }
        } catch Error as err {
            debugLog.Error("SOR " . this.CurrentRow . " HIBA (" . this.state . "): " . err.Message)
            this.FailRow("Hiba: " . err.Message)
            
            ; Menekülés ESC-kel
            Loop 8 {
                if !WinActive(WIN.Main) {
                    Send "{Esc}"
                    Sleep 800
                }
            }
            WinActivate WIN.Main
            Sleep 2000
            
            this.state := "NEXT_ROW"
        }
    }

    LoadRowIfEligible() {
        r := this.CurrentRow
        NyomtatasiNev := Trim(String(this.DataArray[r, 1]))
        Statusz := Trim(String(this.DataArray[r, 7]))
        
        if (NyomtatasiNev = "")
            return false
        
        if (this.Valasztas = "Yes") {
            if (Statusz != "")
                return false
        } else {
            if (Statusz = "OK" || Statusz = "")
                return false
        }

        this.Row := Map(
            "NyomtatasiNev", NyomtatasiNev,
            "SzuresTetelszamNev", Trim(String(this.DataArray[r, 2])),
            "SzuresTetelszamErtek", Trim(String(this.DataArray[r, 3])),
            "FelhasznalonevTipus", Trim(String(this.DataArray[r, 4])),
            "FelhasznlaonevErtek", Trim(String(this.DataArray[r, 5])),
            "IratTargya", Trim(String(this.DataArray[r, 6]))
        )
        return true
    }

    FailRow(msg) {
        try {
            this.ws.Range("H" . this.CurrentRow).Value := msg
        }
        this.ErrorCount++
        debugLog.Error("SOR " . this.CurrentRow . " HIBA: " . msg)
        try {
            this.wb.Save()
        } catch {
        }
    }

    ExitHandler(ExitReason, ExitCode) {
        global xl, wb, debugLog
        
        ToolTip
        debugLog.Info("Kilépés: " . ExitReason)
        
        try {
            if IsSet(xl) && xl {
                xl.ScreenUpdating := true
                xl.Calculation := -4105
                
                if IsSet(wb) && wb {
                    wb.Save()
                }
                
                xl.Quit()
            }
        } catch Error as cleanupErr {
            debugLog.Error("Excel cleanup hiba: " . cleanupErr.Message)
        }
    }
}

; ====== INDÍTÁS ======
global fsm := IktatasFSM()
fsm.Start()

Esc::ExitApp
