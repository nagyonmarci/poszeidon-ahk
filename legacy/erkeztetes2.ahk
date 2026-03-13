#Requires AutoHotkey v2.0
#SingleInstance Force

SetWorkingDir A_ScriptDir
SetControlDelay 20 
SetKeyDelay 50

WinTitle := "ahk_exe Poszeidon.exe"

; ====== DEBUG F1 ======
F1:: {
    if !WinExist(WinTitle) {
        ToolTip "A Poszeidon nem fut!"
        return
    }
    
    try {
        if FileExist(A_ScriptDir . "\debug.txt")
            FileDelete A_ScriptDir . "\debug.txt"
            
        ctrls := WinGetControls(WinTitle)
        txt := ""
        for ctrl in ctrls
            txt .= ctrl . "`n"
            
        FileAppend "Aktív ablak kontrollok:`n" . txt, A_ScriptDir . "\debug.txt"
        ToolTip "Debug: debug.txt frissítve"
    } catch Any as e {
        ToolTip "Hiba a debug során: " . e.Message
    }
    
    SetTimer () => ToolTip(), -2000
}

; ====== EXCEL INICIALIZÁLÁS ======
try {
    ExcelFile := A_ScriptDir . "\adatok.xlsx"
    if !FileExist(ExcelFile) {
        MsgBox "❌ adatok.xlsx nem található!", 16
        ExitApp
    }

    xl := ComObject("Excel.Application")
    xl.Visible := false
    wb := xl.Workbooks.Open(ExcelFile)
    ws := wb.Worksheets(1)

    LastRow := ws.Cells(ws.Rows.Count, "A").End(-4162).Row
} catch Any as e {
    MsgBox "❌ Excel hiba: " . e.Message, 16
    ExitApp
}

if (LastRow < 2) {
    MsgBox "❌ ÜRES EXCEL", 48
    xl.Quit()
    ExitApp
}

if !WinExist(WinTitle) {
    MsgBox "❌ Poszeidon.exe nem fut!", 16
    xl.Quit()
    ExitApp
}

WinActivate WinTitle
WinWaitActive WinTitle
WinMove 39, 0, 1841, 1020, WinTitle
Sleep 800

MsgBox LastRow-1 . " sor feldolgozása indul.", 64

; ====== CIKLUS ======
Loop LastRow - 1 {
    CurrentRow := A_Index + 1
    
    ; Sor szintű hibakezelés
    try {
        ; Adatok beolvasása
        BeerkezesMod   := Trim(String(ws.Range("A" . CurrentRow).Value))
        SzervezetNev   := Trim(String(ws.Range("B" . CurrentRow).Value))
        CimzettNev      := Trim(String(ws.Range("C" . CurrentRow).Value))
        Szamla          := Trim(String(ws.Range("D" . CurrentRow).Value))
        SzamlaSorszama := Trim(String(ws.Range("E" . CurrentRow).Value))
        Felhasznalonev := Trim(String(ws.Range("G" . CurrentRow).Value))
        
        if (BeerkezesMod == "")
            break
        
        ToolTip "Feldolgozás: " . (CurrentRow-1) . "/" . (LastRow-1)
        
        if !WinExist(WinTitle)
            throw Error("A Poszeidon ablak bezárult.")

        WinActivate WinTitle
        
        ; 1. RÁDIÓ ÉS 2. EMAIL
        ControlSetChecked 1, "TSDARadioButton8", WinTitle
        Sleep 300
        ControlChooseString BeerkezesMod, "TSDAComboBox9", WinTitle
        Sleep 300
        
        ; 3-5. SZERVEZET KERESÉS
        ControlClick "TSDABitBtn35", WinTitle
        Sleep 800
        ControlSetText SzervezetNev, "TSDAEdit1", WinTitle
        Sleep 200
        ControlSend "{Enter}", "TSDAEdit1", WinTitle
        Sleep 1200 
        
        ControlClick "TSDABitBtn7", WinTitle
        Sleep 500
        ControlClick "TSDABitBtn27", WinTitle
        Sleep 600
        

        
        ; 6. NYOMTATÁSI NÉV
        try {
            cbHwnd := ControlGetHwnd("TSDAComboBox1", WinTitle)
            ControlFocus cbHwnd, WinTitle
            Sleep 400
            ControlChooseString Felhasznalonev, cbHwnd
        } catch {
            ControlSetText Felhasznalonev, "TSDAComboBox1", WinTitle
            ControlSend "{Enter}", "TSDAComboBox1", WinTitle
        }
        Sleep 400
        
        ; 7. CÍMZETT
        ControlSetText CimzettNev, "TSDAEdit1", WinTitle
        Sleep 300
                
        ; 8. EGYÉB
        ControlFocus "TSDABitBtn1", WinTitle
        ControlClick "TSDABitBtn1", WinTitle
        
        ControlFocus "TSDABitBtn5", WinTitle
        ControlClick "TSDABitBtn5", WinTitle
        
        successEgyeb := false
        Loop 15 {
            try {
                if ControlGetVisible("TSDACheckbox1", WinTitle) {
                    successEgyeb := true
                    break
                }
            }
            Sleep 200
        }

        if !successEgyeb
            throw Error("TSDACheckbox1 nem jelent meg.")

        ControlSetChecked 1, "TSDACheckbox1", WinTitle
        Sleep 200
        ControlChooseString Szamla, "TSDAComboBox2", WinTitle
        ControlSetText SzamlaSorszama, "TSDAMemo1", WinTitle
        Sleep 300
        
        ; 9. TÁRGY
        ControlClick "TSDABitBtn8", WinTitle
        Sleep 300
        ControlSetChecked 1, "TSDACheckbox3", WinTitle
        Sleep 300
        
        ; 10. MENTÉS
        ControlClick "TSDABitBtn37", WinTitle
        Sleep 3500 
        
        ; 11. POPUP BEZÁRÁSA
        Send "{Enter}" 
        Sleep 500
        Send "!{F4}" 
        Sleep 1000
        
        ; 12. ID VISSZAÍRÁSA
        try {
            ws.Range("F" . CurrentRow).Value := Trim(ControlGetText("TSDABitBtn36", WinTitle))
        } catch {
            ws.Range("F" . CurrentRow).Value := "ID nem kinyerhető"
        }

    } catch Any as e {
        ; Hiba naplózása az Excelbe a sor mellé
        try ws.Range("F" . CurrentRow).Value := "HIBA: " . e.Message
        
        ; Megpróbáljuk alaphelyzetbe állítani a felületet (Esc), hogy a következő sor mehessen
        Send "{Esc}"
        Sleep 1000
        continue
    }
}

; ====== LEZÁRÁS ======
try {
    ToolTip
    wb.Save()
    wb.Close(false)
    xl.Quit()
    MsgBox "✅ KÉSZ! Az adatok az F oszlopban vannak.", 64
} catch Any as e {
    MsgBox "Hiba a mentés során: " . e.Message
}

Esc::ExitApp