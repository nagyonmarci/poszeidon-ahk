; ====== IDŐZÍTÉSI KONSTANSOK ======
; Az összes Sleep/timeout érték központosítva.
; Módosítsd itt, ha a Poszeidon lassabban/gyorsabban reagál.

class Timing {
    static Short     := 200    ; Mező fókusz, szövegbevitel
    static Medium    := 500    ; Gombnyomás, combo kiválasztás
    static Long      := 1000   ; Dialógus megjelenés, keresés
    static Search    := 1200   ; Delphi keresési műveletek
    static Save      := 3000   ; Mentés utáni várakozás
    static Stabilize := 2000   ; Ablakaktiválás, popup utáni stabilizálás
    static Radio     := 1500   ; Rádiógomb váltás (lassú UI frissülés)
    static Popup     := 1000   ; Popup megjelenés/bezárás
    static Timer     := 150    ; FSM tick periódus (ms)
}
