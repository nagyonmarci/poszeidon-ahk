#Requires AutoHotkey v2.0
#SingleInstance Force

; Lib betöltése
#Include lib\Timing.ahk
#Include lib\Logger.ahk
#Include lib\ExcelManager.ahk
#Include lib\PoszeidonWindow.ahk
#Include lib\ControlHelper.ahk
#Include lib\BaseFSM.ahk
#Include lib\Cli.ahk

; Workflow betöltése
#Include workflows\IktatasHelyben.ahk

; Indítás (parancssori kapcsolók alkalmazása: /unattended /mode=new|retry)
workflow := Cli.Apply(IktatasHelyben())
workflow.Start()

Esc::ExitApp
