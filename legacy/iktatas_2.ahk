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
    SzuresNev := Trim(ws.Range("B" . CurrentRow).Value)
    SzuresErtek := Trim(ws.Range("C" . CurrentRow).Value)
    SzuresTetelszamNev := Trim(ws.Range("D" . CurrentRow).Value)
    SzuresTetelszamErtek := Trim(ws.Range("E" . CurrentRow).Value)
    FelhasznalonevTipus := Trim(ws.Range("F" . CurrentRow).Value)
    FelhasznlaonevErtek := Trim(ws.Range("G" . CurrentRow).Value)
    Kiadmanyozas := Trim(ws.Range("H" . CurrentRow).Value)
    Hatarido := Trim(ws.Range("I" . CurrentRow).Value)

    CimzettNev := Trim(ws.Range("J" . CurrentRow).Value)
    IratTargya := Trim(ws.Range("K" . CurrentRow).Value)
    Fajl := Trim(ws.Range("L" . CurrentRow).Value)

    Vezeteknev := Trim(ws.Range("Q" . CurrentRow).Value)
    Utonev := Trim(ws.Range("R" . CurrentRow).Value)
    UtonevKetto := Trim(ws.Range("S" . CurrentRow).Value)
    SzuletesiVezeteknev := Trim(ws.Range("T" . CurrentRow).Value)
    SzuletesiUtonev := Trim(ws.Range("U" . CurrentRow).Value)
    SzuletesiUtonevKetto := Trim(ws.Range("V" . CurrentRow).Value)
    SzuletesiDatum := Trim(ws.Range("W" . CurrentRow).Value)
    SzuletesiHely := Trim(ws.Range("X" . CurrentRow).Value)
    AnyjaVezetekneve := Trim(ws.Range("Y" . CurrentRow).Value)
    AnyjaUtoneve := Trim(ws.Range("Z" . CurrentRow).Value)
    AnyjaUtoneveKetto := Trim(ws.Range("AA" . CurrentRow).Value)

    FelhasznlaonevErtekKetto := Trim(ws.Range("AF" . CurrentRow).Value)

    if (NyomtatasiNev = "")
        break

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow

    ; Digitális rádió gomb kiválasztása - Kimenő/belső
    ControlClick "TSDARadioButton7", WinTitle
    Sleep 500

    ; Digitális rádió gomb kiválasztása - Digitális
    ControlClick "TSDARadioButton2", WinTitle
    Sleep 500

    ; Digitális rádió gomb kiválasztása - Elektronikusan kiadmányozható
    ControlClick "TSDARadioButton10", WinTitle
    Sleep 500

    ; Kattintás a Címzettet hozzáad gombra
    ControlClick "TSDABitBtn12", WinTitle
    Sleep 500

    ; Kattintás a Címzettet tallóz ... gombra
    ControlClick "TSDABitBtn6", WinTitle
    Sleep 500

    ; Név ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox1", WinTitle
    Sleep 200
    ControlChooseString NyomtatasiNev, "TSDAComboBox1", WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a Címzett nevét
    ControlFocus "TSDAEdit1", WinTitle
    Sleep 200
    ControlSetText CimzettNev, "TSDAEdit1", WinTitle
    Sleep 200
    ControlSend "{Enter}", "TSDAEdit1", WinTitle
    Sleep 500

    ; Kattintás az OK gombra
    ControlClick "TSDABitBtn7", WinTitle
    Sleep 500

    ; Kattintás a Hivatali/Cégkapu ... gombra
    ControlClick "TSDABitBtn3", WinTitle
    Sleep 500

    ; ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox1", WinTitle
    Sleep 200
    ControlChooseString SzuresNev, "TSDAComboBox1", WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a hivatali kapu nevét
    ControlFocus "TSDAEdit1", WinTitle
    Sleep 200
    ControlSetText SzuresErtek, "TSDAEdit1", WinTitle
    Sleep 200
    ControlSend "{Enter}", "TSDAEdit1", WinTitle
    Sleep 500

    ; Kattintás az OK gombra
    ControlClick "TSDABitBtn5", WinTitle
    Sleep 500

    ; Kattintás az Ügyintéző kiválasztása gombra
    ControlClick "TSDABitBtn32", WinTitle
    Sleep 500

    ; Kattintás a Lekérdezés gombra
    ControlClick "TSDABitBtn1", WinTitle
    Sleep 500

    ; Adatok megadása
    ControlFocus "TSDAEdit10", WinTitle
    Sleep 200
    ControlSetText Vezeteknev, "TSDAEdit10", WinTitle
    Sleep 200

    ControlFocus "TSDAEdit9", WinTitle
    Sleep 100
    ControlSetText Utonev, "TSDAEdit9", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit8", WinTitle
    Sleep 100
    ControlSetText UtonevKetto, "TSDAEdit8", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit7", WinTitle
    Sleep 100
    ControlSetText SzuletesiVezeteknev, "TSDAEdit7", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit6", WinTitle
    Sleep 100
    ControlSetText SzuletesiUtonev, "TSDAEdit6", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit5", WinTitle
    Sleep 100
    ControlSetText SzuletesiUtonevKetto, "TSDAEdit5", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit4", WinTitle
    Sleep 100
    ControlSetText AnyjaVezetekneve, "TSDAEdit4", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit3", WinTitle
    Sleep 100
    ControlSetText AnyjaUtoneve, "TSDAEdit3", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit2", WinTitle
    Sleep 100
    ControlSetText AnyjaUtoneveKetto, "TSDAEdit2", WinTitle
    Sleep 100

    ControlFocus "TSDAEdit1", WinTitle
    Sleep 100
    ControlSetText SzuletesiHely, "TSDAEdit1", WinTitle
    Sleep 100

    ; SzuletesiDatum
    ControlFocus "TcxCustomDropDownInnerEdit1", WinTitle
    Sleep 100
    ControlSetText SzuletesiDatum, "TcxCustomDropDownInnerEdit1", WinTitle
    Sleep 500

    ; Kattintás az Elküld gombra
    ControlClick "TSDABitBtn2", WinTitle
    Sleep 1000

    ; Új ügyirat checkbox bekapcsolása
    ControlSetChecked 1, "TSDACheckbox7", WinTitle
    Sleep 500

    ; Irat tárgyának megadása
    ControlFocus "TSDAMemo2", WinTitle
    Sleep 200
    ControlSetText IratTargya, "TSDAMemo2", WinTitle
    Sleep 500

    ; Fájl csatolása
    ; Kattintás a Fájl tallózás + gombra
    ControlClick "TSDABitBtn87", WinTitle
    Sleep 1500

    ; Fájl mezőbe írja a fájl útvonalát
    ControlFocus "Edit1", WinTitle
    Sleep 200
    ControlSetText Fajl, "Edit1", WinTitle
    Sleep 1500

    ; Kattintás a Megnyitás gombra
    ControlClick "Button2", WinTitle
    Sleep 1500

    ; Kattintás az Irattári tételszám kiválasztó ... gombra
    ControlClick "TSDABitBtn90", WinTitle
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

    ; Kattintás a köröztetés címzettjei gombra
    ControlClick "TSDABitBtn64", WinTitle
    Sleep 1500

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

    ; Határidő megadása
    ControlFocus "TcxCustomDropDownInnerEdit5", WinTitle
    Sleep 200
    ControlSetText Hatarido, "TcxCustomDropDownInnerEdit5", WinTitle
    Sleep 800

    ; Kiadmányozó ComboBox - kiválasztja az elemet a listából
    ControlFocus "TSDAComboBox29", WinTitle
    Sleep 200
    ControlChooseString Kiadmanyozas, "TSDAComboBox29", WinTitle
    Sleep 500

    ; Mentés gomb
    ControlClick "TSDABitBtn92", WinTitle
    Sleep 3000

    ; Popup bezárása
    Send "!{F4}"
    Sleep 1000
    WinActivate WinTitle
    Sleep 3000

    ; TSDABitBtn93 szövegének kiolvasása
    IktatoSzam := ControlGetText("TSDABitBtn91", WinTitle)
    Sleep 200

    ; Excel M oszlopba írás
    if (IktatoSzam != "") {
        ws.Range("M" . CurrentRow).Value := Trim(IktatoSzam)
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
