import os
import json
import time
from pywinauto import Application

# --- BEÁLLÍTÁSOK ---
WIN_TITLE = "Poszeidon Érkeztetés"
JSON_OUTPUT = "ablak_struktura.json"

def get_element_data(element, depth=0):
    """Lekéri az ablak elemeit mélységi korláttal és hibakezeléssel."""
    if depth > 10:  # Ne fusson végtelen ciklusba
        return None
    
    try:
        # Alapvető tulajdonságok kinyerése
        res = {
            "class_name": element.class_name(),
            "texts": element.texts(),
            "control_id": element.control_id(),
            "is_visible": element.is_visible(),
            "rectangle": str(element.rectangle()),
            "children": []
        }
        
        # Gyerekek bejárása
        for child in element.children():
            child_data = get_element_data(child, depth + 1)
            if child_data:
                res["children"].append(child_data)
        return res
    except Exception as e:
        return {"error": str(e)}

def export_structure():
    try:
        # Próbáljunk meg csatlakozni (Rendszergazdaként futtatva az igazi!)
        app = Application(backend="win32").connect(title_re=f".*{WIN_TITLE}.*")
        main_win = app.window(title_re=f".*{WIN_TITLE}.*")
        
        print("🔍 Ablak megtalálva, fókuszálás...")
        main_win.set_focus()
        time.sleep(1) # Várunk, hogy az ablak aktív legyen

        print("🏗️ Struktúra elemzése (ez most már nem lehet null)...")
        structure = get_element_data(main_win)
        
        if structure:
            with open(JSON_OUTPUT, "w", encoding="utf-8") as f:
                json.dump(structure, f, ensure_ascii=False, indent=4)
            print(f"✅ Kész! A struktúra itt található: {os.path.abspath(JSON_OUTPUT)}")
        else:
            print("❌ Valamiért üres maradt a struktúra. Próbáld Rendszergazdaként!")

    except Exception as e:
        print(f"❌ Hiba történt: {e}")
        print("Tipp: Győződj meg róla, hogy a Poszeidon nyitva van és az érkeztető ablak látható!")

if __name__ == "__main__":
    export_structure()