#Requires AutoHotkey v2.0
#SingleInstance Force

SetWorkingDir A_ScriptDir
CoordMode "Mouse", "Screen"
SendMode "Input"

; ====== ABLAK VÁLTOZÓ ======
WinTitle := "ahk_exe Poszeidon.exe"

; ====== KONTROLL VÁLTOZÓK ======
; Radio gombok
RadioKimenoBeelso := "TSDARadioButton7"
RadioDigitalis := "TSDARadioButton2"
RadioElektronikusanKiadmanyozhato := "TSDARadioButton10"

; Gombok
BtnCimzettHozzaad := "TSDABitBtn10"
BtnCimzettTalloz := "TSDABitBtn5"
BtnOK := "TSDABitBtn7"
BtnHivatalCegkapu := "TSDABitBtn3"
BtnOKKetto := "TSDABitBtn5"
BtnUgyintezoKivalaszt := "TSDABitBtn31"
BtnLekerdezes := "TSDABitBtn1"
BtnElkuld := "TSDABitBtn2"
BtnFajlTalloz := "TSDABitBtn88"
BtnMegnyitas := "Button2"
BtnIrattariTetelszamKivalaszto := "TSDABitBtn91"
BtnOKHarom := "TSDABitBtn5"
BtnKoroztettesCimzettjei := "TSDABitBtn65"
BtnOKNegy := "TSDABitBtn5"
BtnMentes := "TSDABitBtn93"
BtnIktatoSzam := "TSDABitBtn91"

; ComboBox-ok
ComboNyomtatasiNev := "TSDAComboBox1"
ComboSzures := "TSDAComboBox1"
ComboTetelszam := "TSDAComboBox1"
ComboFelhasznalonev := "TSDAComboBox1"
ComboKiadmanyozo := "TSDAComboBox29"

; Edit mezők
EditCimzettNev := "TSDAEdit1"
EditSzuresErtek := "TSDAEdit1"
EditVezeteknev := "TSDAEdit10"
EditUtonev := "TSDAEdit9"
EditUtonevKetto := "TSDAEdit8"
EditSzuletesiVezeteknev := "TSDAEdit7"
EditSzuletesiUtonev := "TSDAEdit6"
EditSzuletesiUtonevKetto := "TSDAEdit5"
EditAnyjaVezetekneve := "TSDAEdit4"
EditAnyjaUtoneve := "TSDAEdit3"
EditAnyjaUtoneveKetto := "TSDAEdit2"
EditSzuletesiHely := "TSDAEdit1"
EditFajlUtvonal := "Edit1"
EditTetelszamErtek := "TSDAEdit1"
EditFelhasznalonevErtek := "TSDAEdit1"

; Date picker és egyéb mezők
DateSzuletesiDatum := "TcxCustomDropDownInnerEdit1"
DateHatarido := "TcxCustomDropDownInnerEdit5"
MemoIratTargya := "TSDAMemo2"
CheckboxUjUgyirat := "TSDACheckbox7"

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
    ControlClick RadioKimenoBeelso, WinTitle
    Sleep 500

    ; Digitális rádió gomb kiválasztása - Digitális
    ControlClick RadioDigitalis, WinTitle
    Sleep 600

    ; Digitális rádió gomb kiválasztása - Elektronikusan kiadmányozható
    ControlClick RadioElektronikusanKiadmanyozhato, WinTitle
    Sleep 500

    ; Kattintás a Címzettet hozzáad gombra
    ControlClick BtnCimzettHozzaad, WinTitle
    Sleep 500

    ; Kattintás a Címzettet tallóz ... gombra
    ControlClick BtnCimzettTalloz, WinTitle
    Sleep 500

    ; Név ComboBox - kiválasztja az elemet a listából
    ControlFocus ComboNyomtatasiNev, WinTitle
    Sleep 200
    ControlChooseString NyomtatasiNev, ComboNyomtatasiNev, WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a Címzett nevét
    ControlFocus EditCimzettNev, WinTitle
    Sleep 200
    ControlSetText CimzettNev, EditCimzettNev, WinTitle
    Sleep 200
    ControlSend "{Enter}", EditCimzettNev, WinTitle
    Sleep 500

    ; Kattintás az OK gombra
    ControlClick BtnOK, WinTitle
    Sleep 500

    ; Kattintás a Hivatali/Cégkapu ... gombra
    ControlClick BtnHivatalCegkapu, WinTitle
    Sleep 500

    ; ComboBox - kiválasztja az elemet a listából
    ControlFocus ComboSzures, WinTitle
    Sleep 200
    ControlChooseString SzuresNev, ComboSzures, WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a hivatali kapu nevét
    ControlFocus EditSzuresErtek, WinTitle
    Sleep 200
    ControlSetText SzuresErtek, EditSzuresErtek, WinTitle
    Sleep 200
    ControlSend "{Enter}", EditSzuresErtek, WinTitle
    Sleep 500

    ; Kattintás az OK gombra
    ControlClick BtnOKKetto, WinTitle
    Sleep 500

    ; Kattintás az Ügyintéző kiválasztása gombra
    ControlClick BtnUgyintezoKivalaszt, WinTitle
    Sleep 500

    ; Kattintás a Lekérdezés gombra
    ControlClick BtnLekerdezes, WinTitle
    Sleep 500

    ; Adatok megadása
    ControlFocus EditVezeteknev, WinTitle
    Sleep 200
    ControlSetText Vezeteknev, EditVezeteknev, WinTitle
    Sleep 200

    ControlFocus EditUtonev, WinTitle
    Sleep 100
    ControlSetText Utonev, EditUtonev, WinTitle
    Sleep 100

    ControlFocus EditUtonevKetto, WinTitle
    Sleep 100
    ControlSetText UtonevKetto, EditUtonevKetto, WinTitle
    Sleep 100

    ControlFocus EditSzuletesiVezeteknev, WinTitle
    Sleep 100
    ControlSetText SzuletesiVezeteknev, EditSzuletesiVezeteknev, WinTitle
    Sleep 100

    ControlFocus EditSzuletesiUtonev, WinTitle
    Sleep 100
    ControlSetText SzuletesiUtonev, EditSzuletesiUtonev, WinTitle
    Sleep 100

    ControlFocus EditSzuletesiUtonevKetto, WinTitle
    Sleep 100
    ControlSetText SzuletesiUtonevKetto, EditSzuletesiUtonevKetto, WinTitle
    Sleep 100

    ControlFocus EditAnyjaVezetekneve, WinTitle
    Sleep 100
    ControlSetText AnyjaVezetekneve, EditAnyjaVezetekneve, WinTitle
    Sleep 100

    ControlFocus EditAnyjaUtoneve, WinTitle
    Sleep 100
    ControlSetText AnyjaUtoneve, EditAnyjaUtoneve, WinTitle
    Sleep 100

    ControlFocus EditAnyjaUtoneveKetto, WinTitle
    Sleep 100
    ControlSetText AnyjaUtoneveKetto, EditAnyjaUtoneveKetto, WinTitle
    Sleep 100

    ControlFocus EditSzuletesiHely, WinTitle
    Sleep 100
    ControlSetText SzuletesiHely, EditSzuletesiHely, WinTitle
    Sleep 100

    ; SzuletesiDatum
    ControlFocus DateSzuletesiDatum, WinTitle
    Sleep 100
    ControlSetText SzuletesiDatum, DateSzuletesiDatum, WinTitle
    Sleep 500

    ; Kattintás az Elküld gombra
    ControlClick BtnElkuld, WinTitle
    Sleep 1000

    ; Új ügyirat checkbox bekapcsolása
    ControlSetChecked 1, CheckboxUjUgyirat, WinTitle
    Sleep 500

    ; Irat tárgyának megadása
    ControlFocus MemoIratTargya, WinTitle
    Sleep 200
    ControlSetText IratTargya, MemoIratTargya, WinTitle
    Sleep 500

    ; Fájl csatolása
    ; Kattintás a Fájl tallózás + gombra
    ControlClick BtnFajlTalloz, WinTitle
    Sleep 1500

    ; Fájl mezőbe írja a fájl útvonalát
    ControlFocus EditFajlUtvonal, WinTitle
    Sleep 200
    ControlSetText Fajl, EditFajlUtvonal, WinTitle
    Sleep 1500

    ; Kattintás a Megnyitás gombra
    ControlClick BtnMegnyitas, WinTitle
    Sleep 1500

    ; Kattintás az Irattári tételszám kiválasztó ... gombra
    ControlClick BtnIrattariTetelszamKivalaszto, WinTitle
    Sleep 500

    ; Tételszám ComboBox - kiválasztja az elemet a listából
    ControlFocus ComboTetelszam, WinTitle
    Sleep 200
    ControlChooseString SzuresTetelszamNev, ComboTetelszam, WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a tételszámot
    ControlFocus EditTetelszamErtek, WinTitle
    Sleep 200
    ControlSetText SzuresTetelszamErtek, EditTetelszamErtek, WinTitle
    Sleep 200
    ControlSend "{Enter}", EditTetelszamErtek, WinTitle
    Sleep 1500

    ; Kattintás az OK gombra
    ControlClick BtnOKHarom, WinTitle
    Sleep 1500

    ; Kattintás a köröztetés címzettjei gombra
    ControlClick BtnKoroztettesCimzettjei, WinTitle
    Sleep 1500

    ; Felhasználónév ComboBox - kiválasztja az elemet a listából
    ControlFocus ComboFelhasznalonev, WinTitle
    Sleep 200
    ControlChooseString FelhasznalonevTipus, ComboFelhasznalonev, WinTitle
    Sleep 500

    ; TSDAEdit1 mezőbe írja a felhasználónevet
    ControlFocus EditFelhasznalonevErtek, WinTitle
    Sleep 200
    ControlSetText FelhasznlaonevErtek, EditFelhasznalonevErtek, WinTitle
    Sleep 200
    ControlSend "{Enter}", EditFelhasznalonevErtek, WinTitle
    Sleep 1500

    ; Kattintás az OK gombra
    ControlClick BtnOKNegy, WinTitle
    Sleep 1500

    ; Határidő megadása
    ControlFocus DateHatarido, WinTitle
    Sleep 200
    ControlSetText Hatarido, DateHatarido, WinTitle
    Sleep 800

    ; Kiadmányozó ComboBox - kiválasztja az elemet a listából
    ControlFocus ComboKiadmanyozo, WinTitle
    Sleep 200
    ControlChooseString Kiadmanyozas, ComboKiadmanyozo, WinTitle
    Sleep 500

    ; Mentés gomb
    ControlClick BtnMentes, WinTitle
    Sleep 3000

    ; Popup bezárása
    Send "!{F4}"
    Sleep 1000
    WinActivate WinTitle
    Sleep 3000

    ; TSDABitBtn93 szövegének kiolvasása
    IktatoSzam := ControlGetText(BtnIktatoSzam, WinTitle)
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
