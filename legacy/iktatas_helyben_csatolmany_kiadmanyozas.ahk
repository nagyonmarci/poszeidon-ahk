;#####SETTINGS#####
;What is the preferred method of recording mouse coordinates (screen,window,relative)
;MouseMode=screen
;Record sleep between input actions (true,false)
;RecordSleep=false
try {
isLoop := (A_Args.Has(1) && A_Args[1] == "loop")
while (isLoop || A_Index == 1)
{

StartingValue := 0
i := RegRead("HKEY_CURRENT_USER\SOFTWARE\" A_ScriptName, "i", StartingValue)
RegWrite(i + 1, "REG_DWORD", "HKEY_CURRENT_USER\SOFTWARE\" A_ScriptName, "i")

SetKeyDelay(30)
SendMode("Event")
SetTitleMatchMode(2)
CoordMode("Mouse", "Screen")
;CoordMode("Mouse", "Window")
    ;tt := "Poszeidon Iktatás ahk_class TMainForm"
;WinWait(tt)
;if (!WinActive(tt))
;  WinActivate(tt)
    ;Sleep(859)
    MouseClick("L", 1023, 372) ;screen
    ;MouseClick("L", 296, 123) ;window
    ;MouseClick("L", -69, 27,,,, "R") ;relative
    ;Sleep(281)
    MouseClick("L", 1021, 382) ;screen
    ;MouseClick("L", 294, 133) ;window
    ;MouseClick("L", -2, 10,,,, "R") ;relative
    ;Sleep(375)
    MouseClick("L", 1105, 363) ;screen
    ;MouseClick("L", 378, 114) ;window
    ;MouseClick("L", 84, -19,,,, "R") ;relative
    ;Sleep(664)
    MouseClick("L", 1378, 493) ;screen
    ;MouseClick("L", 651, 244) ;window
    ;MouseClick("L", 273, 130,,,, "R") ;relative
    ;Sleep(390)
    MouseClick("L", 1558, 355) ;screen
    ;MouseClick("L", 831, 106) ;window
    ;MouseClick("L", 180, -138,,,, "R") ;relative
    ;Sleep(140)
    MouseClick("L", 1580, 336) ;screen
    ;MouseClick("L", 853, 87) ;window
    ;MouseClick("L", 22, -19,,,, "R") ;relative
    if (isLoop)
        Sleep(1000)
}
} finally {
  BlockInput(false)
}
ExitApp()

F1::ExitApp()
F6::ExitApp()