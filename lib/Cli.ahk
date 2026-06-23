; ====== PARANCSSORI ARGUMENTUM FELDOLGOZÓ ======
; A run_*.ahk belépési pontok ezzel olvassák ki a felügyelet nélküli (unattended)
; futtatás kapcsolóit, amelyeket a Python agent ad át a VM-en.
;
; Támogatott kapcsolók:
;   /unattended            → MsgBox-ok kihagyása, ExitApp kilépési kóddal
;   /mode=new | /mode=retry → feldolgozási mód (alapértelmezett: new)
;
; Példa:
;   AutoHotkey.exe run_iktatas_helyben.ahk /unattended /mode=new

class Cli {
    ; Beolvassa az A_Args tömböt és a megadott workflow példányra állítja
    ; az Unattended és Mode mezőket. Visszaadja a workflow-t (láncolható).
    static Apply(workflow) {
        for arg in A_Args {
            argLower := StrLower(arg)
            if (argLower = "/unattended" || argLower = "-unattended" || argLower = "--unattended") {
                workflow.Unattended := true
            } else if (SubStr(argLower, 1, 6) = "/mode=") {
                workflow.Mode := SubStr(argLower, 7)
            } else if (SubStr(argLower, 1, 7) = "--mode=") {
                workflow.Mode := SubStr(argLower, 8)
            }
        }
        return workflow
    }
}
