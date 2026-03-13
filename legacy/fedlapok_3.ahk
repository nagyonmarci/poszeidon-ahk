#Requires AutoHotkey v2.0
#SingleInstance Force

SetWorkingDir A_ScriptDir
CoordMode "Mouse", "Screen"
SendMode "Input"

; ====== KONFIGURÁCIÓ ======
WinTitle := "ahk_exe Poszeidon.exe"
ExcelFile := A_ScriptDir . "\m30_iktatoszamok.xlsx"

if !FileExist(ExcelFile) {
    MsgBox "Az Excel fájl nem található!", "Hiba", 16
    ExitApp
}

; ====== MÓD KIVÁLASZTÁSA ======
Valasztas := MsgBox("Igen: Csak a még feldolgozatlan (üres C oszlop) sorok futtatása.`nNem: Hibás sorok újrapróbálása.", "Indítási opciók", 35)

if (Valasztas = "Cancel")
    ExitApp

; ====== EXCEL MEGNYITÁS ======
xl := ComObject("Excel.Application")
xl.Visible := false

; ELŐBB megnyitjuk a fájlt
wb := xl.Workbooks.Open(ExcelFile)
ws := wb.Worksheets(1)

; UTÁNA állítjuk be a sebességoptimalizálást
try {
    xl.ScreenUpdating := false
    xl.Calculation := -4135 ; xlCalculationManual
}

; Adatok beolvasása memóriába
LastRow := ws.Cells(ws.Rows.Count, "A").End(-4162).Row
DataArray := ws.Range("A1:C" . LastRow).Value

WinActivate WinTitle
WinWaitActive WinTitle, , 10
Sleep 2000

; ====== CIKLUS ======
Loop LastRow
{
    CurrentRow := A_Index
    
    ; Adatok kinyerése a memóriából (v2 kompatibilis módon)
    Iktatoszam := DataArray[CurrentRow, 1] ? Trim(String(DataArray[CurrentRow, 1])) : ""
    FajlUtvonal := DataArray[CurrentRow, 2] ? Trim(String(DataArray[CurrentRow, 2])) : ""
    Statusz := DataArray[CurrentRow, 3] ? Trim(String(DataArray[CurrentRow, 3])) : ""

    if (Iktatoszam = "")
        continue

    ; Szűrés
    if (Valasztas = "Yes") { 
        if (Statusz != "") 
            continue
    } else { 
        if (Statusz = "OK" || Statusz = "") 
            continue
    }

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow

    try {
        ControlFocus "TSDAEdit3", WinTitle
        Sleep 200
        ControlSetText Iktatoszam, "TSDAEdit3", WinTitle
        Sleep 200
        ControlSend "{Enter}", "TSDAEdit3", WinTitle
        Sleep 500

        ControlClick "TSDABitBtn19", WinTitle
        Sleep 500

        ControlFocus "TSDAComboBox1", WinTitle
        Sleep 200
        ControlChooseString "TKELOADOIV", "TSDAComboBox1", WinTitle
        Sleep 500

        ControlClick "TSDABitBtn2", WinTitle
        Sleep 2000

        Send("^p")
        Sleep 1000
        
        if WinWaitActive("Print", , 5) 
        {
            Sleep 500
            Send("{Enter}") 
        }
        else 
            throw Error("Print ablak hiányzik")

        if WinWaitActive("ahk_class #32770", , 8) 
        {
            Sleep 500
            ControlFocus "Edit1", "A"
            ControlSetText FajlUtvonal, "Edit1", "A"
            Sleep 500
            ControlSend "{Enter}", "Edit1", "A"
            WinWaitClose "ahk_class #32770", , 10
        }

        if WinWaitActive("Preview", , 5) || WinWaitActive("ahk_class TfrxPreviewForm", , 2)
        {
            Sleep 1000
            Send "!{F4}"
            Sleep 1000
        }
        else 
        {
            Send "!{F4}"
            Sleep 1000
        }
        
        ws.Range("C" . CurrentRow).Value := "OK"
    }
    catch {
        ws.Range("C" . CurrentRow).Value := "Hiba"
        Loop 2 {
            Send("{Esc}")
            Sleep 500
        }
    }
}

; ====== LEZÁRÁS ======
ToolTip
try {
    xl.ScreenUpdating := true
    xl.Calculation := -4105 ; xlCalculationAutomatic
}
wb.Save()
wb.Close(false)
xl.Quit()

MsgBox "Munka befejezve!"

Esc:: {
    try wb.Save()
    ExitApp
}