; ====== LOGGER OSZTÁLY ======
; Általános naplózó osztály időbélyeggel és fájlba írással.
; Forrás: iktatas_helyben_2.ahk

class Logger {
    LogFile := ""
    StartTime := 0
    ShowTooltip := true
    Context := ""

    __New(logDir := "", context := "") {
        if (logDir = "")
            logDir := A_ScriptDir . "\logs"
        if !DirExist(logDir)
            DirCreate(logDir)

        this.Context := context
        this.StartTime := A_TickCount
        this.LogFile := logDir . "\debug_" . Format("{:04d}{:02d}{:02d}_{:02d}{:02d}{:02d}", A_Year, A_Mon, A_MDay, A_Hour, A_Min, A_Sec) . ".log"
        this.WriteHeader()
    }

    SetContext(context) {
        this.Context := context
    }

    WriteHeader() {
        header := "========================================`n"
        header .= "AutoHotkey v2.0 Debug Log`n"
        header .= "========================================`n"
        header .= "Script: " . A_ScriptName . "`n"
        if (this.Context != "")
            header .= "Context: " . this.Context . "`n"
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
        ctx := (this.Context != "") ? "[" . this.Context . "] " : ""
        fullMessage := timestamp . " " . elapsed . " " . levelTag . " " . ctx . message
        FileAppend fullMessage . "`n", this.LogFile
        if (this.ShowTooltip && (level = "ERROR" || level = "OK")) {
            ToolTip fullMessage
            SetTimer(() => ToolTip(), -2000)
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
        this.Log(varName . " = " . String(varValue), "VAR")
    }

    GetLogFile() {
        return this.LogFile
    }
}
