#Requires AutoHotkey v2.0
#SingleInstance Force

; === KONFIGURÁCIÓ ÉS VEZÉRLŐK DEFINIÁLÁSA ===
; Itt módosíthatod a gombok neveit, ha megváltoznának
global CONTROLS := {
    SearchEdit:    "TSDAEdit3",      ; Iktatószám beviteli mező
    PrintPanelBtn: "TSDABitBtn19",   ; Nyomtatványok gomb
    DocCombo:      "TSDAComboBox1",  ; Nyomtatvány választó lenyíló
    DocSelectBtn:  "TSDABitBtn2",    ; Kiválasztás/OK gomb a panelen
    SaveEdit:      "Edit1"           ; Mentés másként ablak elérési út mező
}

global WIN := {
    Main:    "ahk_exe Poszeidon.exe",
    Msg:     "ahk_class TMessageForm",
    Save:    "ahk_class #32770",
    Preview: "ahk_class TfrxPreviewForm"
}

; === BERAGADT EXCEL TAKARÍTÁSA ===
RunWait("taskkill /F /IM excel.exe /T", , "Hide") 

SetWorkingDir A_ScriptDir
CoordMode "Mouse", "Screen"
SendMode "Input"

global xl := unset, wb := unset
ExcelFile := A_ScriptDir . "\m30_iktatoszamok.xlsx"

if !FileExist(ExcelFile) {
    MsgBox "Az Excel fájl nem található!", "Hiba", 16
    ExitApp
}

Valasztas := MsgBox("Igen: Csak feldolgozatlan (üres C oszlop) sorok.`nNem: Hibás sorok újrapróbálása.", "Indítás", 35)
if (Valasztas = "Cancel")
    ExitApp

; ====== EXCEL MEGNYITÁS ======
try {
    xl := ComObject("Excel.Application")
    xl.Visible := false
    wb := xl.Workbooks.Open(ExcelFile)
    ws := wb.Worksheets(1)
    xl.ScreenUpdating := false
    xl.Calculation := -4135
} catch {
    MsgBox "Hiba az Excel megnyitásakor!"
    ExitApp
}

LastRow := ws.Cells(ws.Rows.Count, "A").End(-4162).Row
DataArray := ws.Range("A1:C" . LastRow).Value

WinActivate WIN.Main
WinWaitActive WIN.Main, , 10
Sleep 2000

OnExit(ExitHandler)

; ====== CIKLUS ======
Loop LastRow
{
    CurrentRow := A_Index
    
    ; Adatkinyerés biztonságosan
    Iktatoszam := (DataArray.HasProp("MaxIndex") && CurrentRow <= DataArray.MaxIndex(1)) ? Trim(String(DataArray[CurrentRow, 1])) : ""
    FajlUtvonal := (DataArray.HasProp("MaxIndex") && CurrentRow <= DataArray.MaxIndex(1)) ? Trim(String(DataArray[CurrentRow, 2])) : ""
    Statusz := (DataArray.HasProp("MaxIndex") && CurrentRow <= DataArray.MaxIndex(1)) ? Trim(String(DataArray[CurrentRow, 3])) : ""

    if (Iktatoszam = "")
        continue

    ; Szűrési logika
    if (Valasztas = "Yes") {
        if (Statusz != "")
            continue
    } else {
        if (Statusz = "OK" || Statusz = "")
            continue
    }

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow . "`nIktatószám: " . Iktatoszam

    try {
        ; 1. Keressük meg az iktatószámot
        ControlFocus CONTROLS.SearchEdit, WIN.Main
        ControlSetText Iktatoszam, CONTROLS.SearchEdit, WIN.Main
        Sleep 200
        ControlSend "{Enter}", CONTROLS.SearchEdit, WIN.Main
        Sleep 1000

        ; Ellenőrzés: ha hibaablak ugrik fel
        if WinActive(WIN.Msg) {
            Send("{Esc}")
            throw Error("Nem található")
        }

        ; 2. Nyomtatványok gomb
        ControlClick CONTROLS.PrintPanelBtn, WIN.Main
        if !WinWaitActive(WIN.Main, , 5)
            throw Error("Panel hiba")
        Sleep 800

        ; 3. Kiválasztás
        ControlFocus CONTROLS.DocCombo, WIN.Main
        ControlChooseString "TKELOADOIV", CONTROLS.DocCombo, WIN.Main
        Sleep 500
        ControlClick CONTROLS.DocSelectBtn, WIN.Main
        Sleep 2000

        ; 4. Nyomtatás
        Send("^p")
        if !WinWaitActive("Print", , 5) 
            throw Error("Nincs Print ablak")
        
        Sleep 500
        Send("{Enter}") 

        ; 5. Mentés
        if !WinWaitActive(WIN.Save, , 8)
            throw Error("Nincs mentés ablak")

        ControlFocus CONTROLS.SaveEdit, "A"
        ControlSetText FajlUtvonal, CONTROLS.SaveEdit, "A"
        Sleep 1500
        ControlSend "{Enter}", CONTROLS.SaveEdit, "A"
        WinWaitClose WIN.Save, , 10

        ; 6. Preview bezárása
        if WinWaitActive("Preview", , 5) || WinWaitActive(WIN.Preview, , 2)
        {
            Sleep 1000
            Send "!{F4}"
            Sleep 1000
        }
        
        ws.Range("C" . CurrentRow).Value := "OK"
    }
    catch Error as err {
        ws.Range("C" . CurrentRow).Value := "Hiba: " . err.Message
        Loop 2 {
            if WinActive("Print") || WinActive(WIN.Save) || WinActive("Preview") || WinActive(WIN.Preview) || WinActive(WIN.Msg)
            {
                Send("{Esc}")
                Sleep 500
            }
        }
    }
}

MsgBox "Kész!"
ExitApp

; ====== BIZTONSÁGI KILÉPÉS ======
ExitHandler(ExitReason, ExitCode) {
    global xl, wb
    ToolTip
    try {
        if IsSet(xl) {
            xl.ScreenUpdating := true
            xl.Calculation := -4105
            if IsSet(wb)
                wb.Save()
            xl.Quit()
        }
    }
}

Esc:: ExitApp