; ====== POSZEIDON ABLAKKEZELŐ ======
; Központosított ablakműveletek, kontroll interakciók, popup recovery.

class PoszeidonWindow {
    static WinTitle     := "ahk_exe Poszeidon.exe"
    static MsgClass     := "ahk_class TMessageForm"
    static SaveClass    := "ahk_class #32770"
    static PreviewClass := "ahk_class TfrxPreviewForm"

    ; ── Ablakkezelés ──

    static Activate(timeout := 10) {
        WinActivate(this.WinTitle)
        return WinWaitActive(this.WinTitle, , timeout)
    }

    static EnsureActive(timeout := 10) {
        if !this.Activate(timeout)
            throw Error("Poszeidon ablak nem aktiválható")
    }

    static IsActive() {
        return WinActive(this.WinTitle)
    }

    ; ── Kontroll műveletek ──

    static ControlExists(control) {
        try {
            hwnd := ControlGetHwnd(control, this.WinTitle)
            return (hwnd != "" && hwnd != 0)
        } catch {
            return false
        }
    }

    static WaitForControl(control, timeout := 3000) {
        start := A_TickCount
        while (A_TickCount - start < timeout) {
            if this.ControlExists(control)
                return true
            Sleep 50
        }
        return false
    }

    static WaitForVisible(control, timeout := 3000) {
        start := A_TickCount
        while (A_TickCount - start < timeout) {
            try {
                if ControlGetVisible(control, this.WinTitle)
                    return true
            }
            Sleep 200
        }
        return false
    }

    static SetText(control, value, delay := 0) {
        if (delay = 0)
            delay := Timing.Short
        ControlFocus(control, this.WinTitle)
        Sleep delay
        ControlSetText(value, control, this.WinTitle)
        Sleep delay
    }

    static Click(control, delay := 0) {
        if (delay = 0)
            delay := Timing.Medium
        ControlClick(control, this.WinTitle, , , , "NA")
        Sleep delay
    }

    static Choose(control, value, delay := 0) {
        if (delay = 0)
            delay := Timing.Medium
        ControlFocus(control, this.WinTitle)
        Sleep Timing.Short
        ControlChooseString(value, control, this.WinTitle)
        Sleep delay
    }

    static SetChecked(control, state := 1, delay := 0) {
        if (delay = 0)
            delay := Timing.Short
        if this.ControlExists(control) {
            ControlSetChecked(state, control, this.WinTitle)
            Sleep delay
        }
    }

    static GetText(control) {
        try {
            return Trim(ControlGetText(control, this.WinTitle))
        } catch {
            return ""
        }
    }

    static SendKeys(control, keys, delay := 0) {
        if (delay = 0)
            delay := Timing.Medium
        ControlFocus(control, this.WinTitle)
        Sleep Timing.Short
        ControlSend(keys, control, this.WinTitle)
        Sleep delay
    }

    static FocusAndSet(control, value, delay := 0) {
        if (delay = 0)
            delay := Timing.Short
        ControlFocus(control, this.WinTitle)
        Sleep delay
        ControlSetText(value, control, this.WinTitle)
        Sleep delay
    }

    ; ── Dialóguskezelés ──

    static DismissPopup(maxRetries := 3) {
        Loop maxRetries {
            if WinActive(this.MsgClass) {
                Send "{Enter}"
                Sleep Timing.Popup
            } else if !WinActive(this.WinTitle) {
                Send "!{F4}"
                Sleep Timing.Popup
            } else {
                return true
            }
        }
        return WinActive(this.WinTitle)
    }

    static ClosePreview() {
        if WinWaitActive(this.PreviewClass, , 5) || WinWaitActive("Preview", , 2) {
            Sleep Timing.Popup
            Send "!{F4}"
            Sleep Timing.Popup
        }
    }

    static CloseSaveDialog(filePath) {
        if !WinWaitActive(this.SaveClass, , 8)
            throw Error("Mentés ablak nem jelent meg")
        ControlFocus("Edit1", "A")
        ControlSetText(filePath, "Edit1", "A")
        Sleep Timing.Radio
        ControlSend("{Enter}", "Edit1", "A")
        WinWaitClose(this.SaveClass, , 10)
    }

    static RecoverToMainWindow(maxEscPresses := 8) {
        Loop maxEscPresses {
            if WinActive(this.WinTitle)
                return true
            Send "{Esc}"
            Sleep 800
        }
        this.Activate()
        Sleep Timing.Stabilize
        return WinActive(this.WinTitle)
    }
}
