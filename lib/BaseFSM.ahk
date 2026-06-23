; ====== ALAP ÁLLAPOTGÉP (FSM) ======
; Timer-alapú tick loop, soronkénti feldolgozás, Excel és Logger integráció.
; Minden workflow ebből származik.

class BaseFSM {
    State := "INIT"
    CurrentRow := 0
    SuccessCount := 0
    ErrorCount := 0
    Mode := ""             ; "new" vagy "retry"
    Unattended := false    ; felügyelet nélküli mód (MsgBox-ok kihagyása, ExitApp kilépési kóddal)
    Row := Map()
    Logger := ""
    Excel := ""

    ; ── Konfigurálás (leszármazott felülírja) ──

    GetConfig() {
        ; Leszármazott KÖTELEZŐEN felülírja:
        return {
            ExcelFile: "",        ; Excel fájl útvonala
            StatusCol: "",        ; Státusz oszlop betűjele
            DataRange: "",        ; Bulk olvasási tartomány (pl. "A1:G")
            TimerPeriod: Timing.Timer,
            WorkflowName: "Base"
        }
    }

    ; Leszármazott definiálja a feldolgozási lépéseket
    ProcessRow() {
        throw Error("ProcessRow() nincs implementálva a leszármazottban")
    }

    ; Leszármazott olvassa be az adatokat a this.Row Map-be
    LoadRow(rowNum) {
        throw Error("LoadRow() nincs implementálva a leszármazottban")
    }

    ; ── Életciklus ──

    Start() {
        cfg := this.GetConfig()
        this.Logger := Logger(A_ScriptDir . "\logs", cfg.WorkflowName)
        this.Excel := ExcelManager(cfg.ExcelFile, cfg.StatusCol, cfg.DataRange, this.Logger)

        this.Logger.Step(1, "Workflow indítása: " . cfg.WorkflowName)

        SetControlDelay 100
        SetWorkingDir A_ScriptDir
        CoordMode "Mouse", "Screen"
        SendMode "Input"

        OnExit(ObjBindMethod(this, "ExitHandler"))
        SetTimer(ObjBindMethod(this, "Tick"), cfg.TimerPeriod)
    }

    Tick() {
        try {
            Switch this.State {
                Case "INIT":
                    this.DoInit()
                Case "CHECK_FILE":
                    this.DoCheckFile()
                Case "ASK_MODE":
                    this.DoAskMode()
                Case "OPEN_EXCEL":
                    this.DoOpenExcel()
                Case "ACTIVATE_MAIN":
                    this.DoActivateMain()
                Case "NEXT_ROW":
                    this.DoNextRow()
                Case "PROCESS_ROW":
                    this.DoProcessRow()
                Case "DONE":
                    this.DoDone()
                Default:
                    throw Error("Ismeretlen állapot: " . this.State)
            }
        } catch Error as err {
            this.Logger.Error("SOR " . this.CurrentRow . " HIBA (" . this.State . "): " . err.Message)
            ; Felügyelet nélküli módban a setup fázis (még nincs sorfeldolgozás) hibája végzetes.
            if (this.Unattended && this.CurrentRow = 0)
                ExitApp 3   ; setup hiba: pl. Poszeidon ablak nem aktiválható
            this.FailRow("Hiba: " . err.Message)
            PoszeidonWindow.RecoverToMainWindow()
            this.State := "NEXT_ROW"
        }
    }

    ; ── Állapotkezelők ──

    DoInit() {
        this.Logger.Info("Inicializálás...")
        this.State := "CHECK_FILE"
    }

    DoCheckFile() {
        this.Logger.Step(2, "Excel fájl keresése")
        cfg := this.GetConfig()
        if !FileExist(cfg.ExcelFile) {
            this.Logger.Error("Fájl nem található: " . cfg.ExcelFile)
            if (this.Unattended)
                ExitApp 3   ; setup hiba: nincs input fájl
            MsgBox "Az Excel fájl nem található!", "Hiba", 16
            ExitApp
        }
        this.Logger.Success("Excel fájl megtalálva")
        this.State := "ASK_MODE"
    }

    DoAskMode() {
        this.Logger.Step(3, "Feldolgozási mód kiválasztása")
        if (this.Unattended) {
            ; Felügyelet nélküli módban a Mode-ot a hívó (run_*.ahk) állítja be.
            if (this.Mode = "")
                this.Mode := "new"
            this.Logger.Info("Felügyelet nélküli mód: " . this.Mode)
            this.State := "OPEN_EXCEL"
            return
        }
        cfg := this.GetConfig()
        this.Mode := ExcelManager(cfg.ExcelFile, cfg.StatusCol, cfg.DataRange).AskMode()
        this.Logger.Info("Kiválasztott mód: " . this.Mode)
        this.State := "OPEN_EXCEL"
    }

    DoOpenExcel() {
        this.Logger.Step(4, "Excel fájl megnyitása")
        this.Excel.Open()
        this.Logger.Variable("LastRow", this.Excel.LastRow)
        this.State := "ACTIVATE_MAIN"
    }

    DoActivateMain() {
        this.Logger.Step(5, "Poszeidon ablak aktiválása")
        PoszeidonWindow.EnsureActive()
        Sleep Timing.Stabilize
        this.Logger.Success("Poszeidon ablak aktív")
        this.CurrentRow := 0
        this.State := "NEXT_ROW"
    }

    DoNextRow() {
        this.CurrentRow += 1
        if (this.CurrentRow > this.Excel.LastRow) {
            this.State := "DONE"
            return
        }

        ; Első oszlop üres → kihagyás
        firstCol := this.Excel.GetCellValue(this.CurrentRow, 1)
        if (firstCol = "") {
            return  ; marad NEXT_ROW, következő tick lép tovább
        }

        ; Státusz alapú szűrés
        statusValue := this.Excel.GetCellByName(this.CurrentRow, this.Excel.StatusCol)
        if !this.Excel.IsRowEligible(this.CurrentRow, this.Mode, statusValue) {
            return
        }

        ; Adatbetöltés
        this.LoadRow(this.CurrentRow)
        this.Logger.Debug("SOR " . this.CurrentRow . " feldolgozása...")
        ToolTip "Feldolgozás: " . this.CurrentRow . " / " . this.Excel.LastRow

        PoszeidonWindow.EnsureActive(5)
        this.State := "PROCESS_ROW"
    }

    DoProcessRow() {
        try {
            this.ProcessRow()
            this.SucceedRow("OK")
        } catch Error as err {
            this.FailRow("Hiba: " . err.Message)
            PoszeidonWindow.RecoverToMainWindow()
        }
        this.State := "NEXT_ROW"
    }

    DoDone() {
        ToolTip
        this.Logger.Step(7, "KÉSZ")
        this.Logger.Success("Sikeres: " . this.SuccessCount . " | Hibás: " . this.ErrorCount)
        this.Excel.Save()
        if (this.Unattended) {
            ; Kilépési kód: 0 = minden sor OK, 2 = kész sor-hibákkal.
            ExitApp (this.ErrorCount > 0) ? 2 : 0
        }
        MsgBox "Kész!`nOK: " . this.SuccessCount . "`nHiba: " . this.ErrorCount . "`nLog: " . this.Logger.GetLogFile()
        ExitApp
    }

    ; ── Sor eredmény kezelése ──

    SucceedRow(msg := "OK") {
        this.Excel.WriteStatus(this.CurrentRow, msg)
        this.SuccessCount++
        this.Logger.Success("SOR " . this.CurrentRow . ": " . msg)
        this.Excel.Save()
    }

    FailRow(msg) {
        this.Excel.WriteStatus(this.CurrentRow, msg)
        this.ErrorCount++
        this.Logger.Error("SOR " . this.CurrentRow . ": " . msg)
        this.Excel.Save()
    }

    ; ── Kilépéskezelő ──

    ExitHandler(ExitReason, ExitCode) {
        ToolTip
        this.Logger.Info("Kilépés: " . ExitReason)
        try {
            this.Excel.Close()
        }
    }
}
