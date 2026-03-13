#Requires AutoHotkey v2.0
#SingleInstance Force
#SingleInstance Off

WinTitle := "ahk_exe Poszeidon.exe"
SetControlDelay -1

TestRadio() {
    WinActivate WinTitle
    Sleep 500
    
    ; 1. TEXT ELLENŐRZÉS
    Text := ControlGetText("TSDARadioButton8", WinTitle)
    MsgBox "Radio text: '" . Text . "'"
    
    ; 2. CHECKED ELLENŐRZÉS
    IsChecked := ControlGetChecked("TSDARadioButton8", WinTitle)
    MsgBox "Checked: " . IsChecked
    
    ; 3. SET CHECKED (EZ A KULCS!)
    ControlSetChecked true, "TSDARadioButton8", WinTitle
    Sleep 500
    MsgBox "SET CHECKED true`nPötty bekerült?"
    
    ; 4. DUPLA KATTINTÁS PRÓBA
    ControlClick "TSDARadioButton8", WinTitle,, "Left", 2  ; 2 kattintás
    Sleep 500
    MsgBox "Dupla katt`nPötty OK?"
}

TestButton() {
    WinActivate WinTitle
    ControlSetChecked true, "TSDACheckbox1", WinTitle
    MsgBox "Checkbox kipróbálva"
}

F1:: TestRadio()
F2:: TestButton()
F3:: {
    ; EGÉR KATT A RADIORA (Window Spy-val pozíció)
    WinActivate WinTitle
    MouseGetPos(&x, &y)
    Click x, y, 2  ; Dupla katt a kurzor alatt
    MsgBox "Egér dupla katt (" . x . "," . y . ")"
}

MsgBox "ÚJ TESZT!`nF1=Radio teljes teszt`nF2=Checkbox teszt`nF3=Egér dupla katt", 64
