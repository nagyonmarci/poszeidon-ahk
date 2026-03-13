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
; Igen: Csak az üresek | Nem: A hibásak (amik nem "OK" és nem üresek)
Valasztas := MsgBox("Igen: Csak a még feldolgozatlan (üres C oszlop) sorok futtatása.`nNem: Hibás sorok újrapróbálása.", "Indítási opciók", 35)

if (Valasztas = "Cancel")
    ExitApp

; ====== EXCEL MEGNYITÁS ======
xl := ComObject("Excel.Application")
xl.Visible := false
wb := xl.Workbooks.Open(ExcelFile)
ws := wb.Worksheets(1)

LastRow := ws.Cells(ws.Rows.Count, "A").End(-4162).Row

WinActivate WinTitle
WinWaitActive WinTitle, , 10
Sleep 2000

; ====== CIKLUS ======
Loop LastRow
{
    CurrentRow := A_Index
    Iktatoszam := Trim(ws.Range("A" . CurrentRow).Value)
    FajlUtvonal := Trim(ws.Range("B" . CurrentRow).Value)
    Statusz := Trim(ws.Range("C" . CurrentRow).Value)

    if (Iktatoszam = "")
        break

    ; Szűrés a választott mód alapján
    if (Valasztas = "Yes") { 
        if (Statusz != "") ; Ha nem üres, átugorjuk
            continue
    } else { 
        if (Statusz = "OK" || Statusz = "") ; Ha már OK vagy még üres, átugorjuk
            continue
    }

    ToolTip "Feldolgozás: " . CurrentRow . " / " . LastRow

    try {
        ; TSDAEdit3 mezőbe írja az iktatószámot
        ControlFocus "TSDAEdit3", WinTitle
        Sleep 200
        ControlSetText Iktatoszam, "TSDAEdit3", WinTitle
        Sleep 200
        ControlSend "{Enter}", "TSDAEdit3", WinTitle
        Sleep 500

        ; Kattintás a Nyomtatványok gombra
        ControlClick "TSDABitBtn19", WinTitle
        Sleep 500

        ; ComboBox - kiválasztja az elemet a listából
        ControlFocus "TSDAComboBox1", WinTitle
        Sleep 200
        ControlChooseString "TKELOADOIV", "TSDAComboBox1", WinTitle
        Sleep 500

        ; Kattintás az OK gombra
        ControlClick "TSDABitBtn2", WinTitle
        Sleep 2000

        ; Nyomtatás párbeszédpanel (Print ablak)
        Send("^p")
        Sleep 1000
        
        if WinWaitActive("Print", , 5) 
        {
            Sleep 500
            Send("{Enter}") ; Nyomtatás indítása
        }
        else 
        {
            throw Error("A 'Print' ablak nem jelent meg.")
        }

        ; Mentési ablak kezelése (PDF mentés útvonala)
        if WinWaitActive("ahk_class #32770", , 8) 
        {
            Sleep 500
            ControlFocus "Edit1", "A"
            ControlSetText FajlUtvonal, "Edit1", "A"
            Sleep 500
            ControlSend "{Enter}", "Edit1", "A"
            
            ; Megvárjuk, amíg eltűnik a mentés ablak
            WinWaitClose "ahk_class #32770", , 10
        }

        ; === PREVIEW ABLAK BEZÁRÁSA ===
        ; Megvárjuk a Preview ablakot (ha "Preview" a címe, vagy a FastReport osztálya)
        if WinWaitActive("Preview", , 5) || WinWaitActive("ahk_class TfrxPreviewForm", , 2)
        {
            Sleep 1000 ; Itt is tartjuk a szünetet a biztonság kedvéért
            Send "!{F4}"
            Sleep 1000
        }
        else 
        {
            ; Ha nem detektálható a Preview ablak név szerint, de nyitva maradt
            Send "!{F4}"
            Sleep 1000
        }
        
        ; Siker rögzítése
        ws.Range("C" . CurrentRow).Value := "OK"
    }
    catch {
        ; Hiba rögzítése
        ws.Range("C" . CurrentRow).Value := "Hiba"
        
        ; Alaphelyzetbe állítás: minden segédablakot megpróbálunk bezárni
        Loop 3 {
            if WinActive("Print") || WinActive("ahk_class #32770") || WinActive("Preview") || WinActive("ahk_class TfrxPreviewForm")
            {
                Send("{Esc}")
                Sleep 500
            }
        }
        Sleep 500
    }
}

ToolTip
wb.Save()
wb.Close(false)
xl.Quit()

MsgBox "Munka befejezve!"

Esc:: {
    try wb.Save()
    ExitApp
}