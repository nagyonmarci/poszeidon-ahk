#Requires AutoHotkey v2.0
#SingleInstance Force

SetWorkingDir A_ScriptDir
CoordMode "Mouse", "Screen"
SendMode "Input"

; ====== ABLAK VÁLTOZÓ ======
WinTitle := "ahk_exe Poszeidon.exe"

; ====== POSZEIDON ABLAK BEÁLLÍTÁS ======

WinActivate WinTitle
WinWaitActive WinTitle, , 10
Sleep 2000

; ====== EXCEL MEGNYITÁS ======
ExcelFile := A_ScriptDir . "\m30_iktatoszamok.xlsx"

if !FileExist(ExcelFile) {
    MsgBox "Az iktatas.xlsx fájl nem található!", "Hiba", 16
    ExitApp
}

xl := ComObject("Excel.Application")
xl.Visible := false
wb := xl.Workbooks.Open(ExcelFile)
ws := wb.Worksheets(1)

LastRow := ws.Cells(ws.Rows.Count, "A").End(-4162).Row

MsgBox "Munka: " . LastRow . " sor indul..."
Sleep 2000

; ====== MINDEN SOR FELDOLGOZÁSA ======
Loop LastRow
{
    CurrentRow := A_Index

    Iktatoszam := Trim(ws.Range("A" . CurrentRow).Value)
    FajlUtvonal := Trim(ws.Range("B" . CurrentRow).Value)

    if (Iktatoszam = "")
        break

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow


    ; TSDAEdit3 mezőbe írja az iktatószámot
    ControlFocus "TSDAEdit3", WinTitle
    Sleep 200
    ControlSetText Iktatoszam, "TSDAEdit3", WinTitle
    Sleep 200
    ControlSend "{Enter}", "TSDAEdit3", WinTitle
    Sleep 500

    ; Kattintás a Nyomtatványok gombra
    ControlClick "TSDABitBtn21", WinTitle
    Sleep 500

    ; ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox1", WinTitle
    Sleep 200
    ControlChooseString "TKELOADOIV", "TSDAComboBox1", WinTitle
    Sleep 500

    ; Kattintás az OK gombra
    ControlClick "TSDABitBtn2", WinTitle
    Sleep 2000

    ; Nyomtatás párbeszédpanel
    Send("^p")
    
    if WinWaitActive("Print", , 5) 
    {
        Sleep 500
        Send("{Enter}") ; Megnyomja a nyomtatást a panelen
    }
    else 
    {
        MsgBox "A 'Print' ablak nem jelent meg időben!"
        break
    }

    ; Megvárjuk a mentési ablakot (Mentés másként / Save As)
    ; Ez általában akkor jön fel, ha PDF-be nyomtatsz
    if WinWaitActive("ahk_class #32770", , 5) 
    {
        Sleep 500
        ControlFocus "Edit1", "A"
        ControlSetText FajlUtvonal, "Edit1", "A"
        Sleep 500
        ControlSend "{Enter}", "Edit1", "A"
        
        ; Megvárjuk, amíg eltűnik a mentés ablak (elkészült a fájl)
        WinWaitClose "ahk_class #32770", , 10
    }

    ; Visszatérés a Poszeidonhoz és a popup lezárása
    WinActivate WinTitle
    Sleep 500
    Send "!{F4}"
    Sleep 1000

}

; ToolTip eltüntetése
ToolTip

; Excel mentése és bezárása
wb.Save()
Sleep 500
wb.Close(false)
xl.Quit()

MsgBox "Munka befejezve! " . LastRow . " sor sikeresen feldolgozva."

Esc:: ExitApp
