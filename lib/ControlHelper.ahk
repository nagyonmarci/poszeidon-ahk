; ====== ÖSSZETETT KONTROLL MŰVELETEK ======
; Többlépéses kontroll-interakciós minták, amelyek több workflowban is ismétlődnek.

class ControlHelper {

    ; Keresés dialógus minta: gomb megnyitás → combo kiválasztás → edit szöveg → Enter → OK gomb
    ; Használat: iktatás (felhasználó/tételszám kiválasztás), érkeztetés (szervezet keresés)
    static SearchAndSelect(openBtn, combo, comboValue, edit, editValue, okBtn) {
        Poszi := PoszeidonWindow

        ; Dialógus megnyitása
        Poszi.Click(openBtn, Timing.Long)

        ; Szűrés kiválasztása
        Poszi.Choose(combo, comboValue)

        ; Keresőérték beírása + Enter
        Poszi.FocusAndSet(edit, editValue)
        Poszi.SendKeys(edit, "{Enter}", Timing.Search)

        ; OK gomb
        Poszi.Click(okBtn, Timing.Stabilize)
    }

    ; Nyomtatás PDF-be minta (fedlapok workflow)
    static PrintToPDF(filePath) {
        Poszi := PoszeidonWindow

        ; Ctrl+P nyomtatás
        Send("^p")
        if !WinWaitActive("Print", , 5)
            throw Error("Print ablak nem jelent meg")
        Sleep Timing.Medium
        Send("{Enter}")

        ; Mentés másként dialógus
        Poszi.CloseSaveDialog(filePath)

        ; Preview bezárás
        Poszi.ClosePreview()
    }

    ; Iktatószám kiolvasása (dinamikus keresés a kontrollokban)
    static GetIktatoSzam(primaryControl := "TSDABitBtn56") {
        Poszi := PoszeidonWindow

        ; Először a megadott kontrollból
        text := Poszi.GetText(primaryControl)
        if (text != "")
            return text

        ; Dinamikus keresés: számot tartalmazó kontrollok
        try {
            for ctrl in WinGetControls(Poszi.WinTitle) {
                try {
                    ctrlText := ControlGetText(ctrl, Poszi.WinTitle)
                    if RegExMatch(ctrlText, "i)\b\d{4,}\b") || RegExMatch(ctrlText, "i)\d{4,}/\d+") {
                        return Trim(ctrlText)
                    }
                }
            }
        }
        return ""
    }
}
