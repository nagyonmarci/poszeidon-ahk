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
ExcelFile := A_ScriptDir . "\iktatas.xlsx"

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

    NyomtatasiNev := Trim(ws.Range("A" . CurrentRow).Value)
    SzuresTetelszamNev := Trim(ws.Range("B" . CurrentRow).Value)
    SzuresTetelszamErtek := Trim(ws.Range("C" . CurrentRow).Value)
    FelhasznalonevTipus := Trim(ws.Range("D" . CurrentRow).Value)
    FelhasznlaonevErtek := Trim(ws.Range("E" . CurrentRow).Value)
    IratTargya := Trim(ws.Range("F" . CurrentRow).Value)

    if (NyomtatasiNev = "")
        break

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow

    ; Helyben rádió gomb kiválasztása - Helyben
    ControlClick "TSDARadioButton6", WinTitle
    Sleep 500

    ; Kattintás az Ügyintéző kiválasztása ... gombra
    ControlClick "TSDABitBtn5", WinTitle
    Sleep 500

    ; Felhasználónév ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox1", WinTitle
    Sleep 200
    ControlChooseString FelhasznalonevTipus, "TSDAComboBox1", WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a felhasználónevet
    ControlFocus "TSDAEdit1", WinTitle
    Sleep 200
    ControlSetText FelhasznlaonevErtek, "TSDAEdit1", WinTitle
    Sleep 200
    ControlSend "{Enter}", "TSDAEdit1", WinTitle
    Sleep 1500

    ; Kattintás az OK gombra
    ControlClick "TSDABitBtn5", WinTitle
    Sleep 1500

    ; Új ügyirat checkbox bekapcsolása
    ControlSetChecked 1, "TSDACheckbox7", WinTitle
    Sleep 500

    ; Irat tárgyának megadása
    ControlFocus "TSDAMemo2", WinTitle
    Sleep 200
    ControlSetText IratTargya, "TSDAMemo2", WinTitle
    Sleep 500

    ; Kattintás az Irattári tételszám kiválasztó ... gombra
    ControlClick "TSDABitBtn59", WinTitle
    Sleep 500

    ; Tételszám ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox1", WinTitle
    Sleep 200
    ControlChooseString SzuresTetelszamNev, "TSDAComboBox1", WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a tételszámot
    ControlFocus "TSDAEdit1", WinTitle
    Sleep 200
    ControlSetText SzuresTetelszamErtek, "TSDAEdit1", WinTitle
    Sleep 200
    ControlSend "{Enter}", "TSDAEdit1", WinTitle
    Sleep 1500

    ; Kattintás az OK gombra
    ControlClick "TSDABitBtn5", WinTitle
    Sleep 1500

    ; Mentés gomb
    ControlClick "TSDABitBtn59", WinTitle
    Sleep 4000

    ; Popup bezárása
    Send "!{F4}"
    Sleep 1000
    WinActivate WinTitle
    Sleep 3000

    ; TSDABitBtn93 szövegének kiolvasása
    IktatoSzam := ControlGetText("TSDABitBtn58", WinTitle)
    Sleep 200

    ; Excel G oszlopba írás
    if (IktatoSzam != "") {
        ws.Range("G" . CurrentRow).Value := Trim(IktatoSzam)
    }
    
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
