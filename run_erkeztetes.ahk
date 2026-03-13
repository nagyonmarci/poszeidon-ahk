#Requires AutoHotkey v2.0
#SingleInstance Force

; Lib betöltése
#Include lib\Timing.ahk
#Include lib\Logger.ahk
#Include lib\ExcelManager.ahk
#Include lib\PoszeidonWindow.ahk
#Include lib\ControlHelper.ahk
#Include lib\BaseFSM.ahk

; Workflow betöltése
#Include workflows\Erkeztetes.ahk

; Indítás
workflow := Erkeztetes()
workflow.Start()

Esc::ExitApp
