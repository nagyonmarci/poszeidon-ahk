import os
import time
import win32com.client
from pywinauto import Application

# --- BEÁLLÍTÁSOK ---
EXE_PATH = "Poszeidon.exe" 
WIN_TITLE = "Poszeidon Érkeztetés"
EXCEL_NAME = "adatok.xlsx"

def run_automation():
    # 1. EXCEL MEGNYITÁSA
    excel_path = os.path.join(os.getcwd(), EXCEL_NAME)
    if not os.path.exists(excel_path):
        print(f"❌ {EXCEL_NAME} nem található!")
        return

    xl = win32com.client.Dispatch("Excel.Application")
    xl.Visible = False
    try:
        wb = xl.Workbooks.Open(excel_path)
        ws = wb.Worksheets(1)
    except Exception as e:
        print(f"❌ Excel hiba: {e}")
        xl.Quit()
        return

    last_row = ws.Cells(ws.Rows.Count, 1).End(-4162).Row

    # 2. CSATLAKOZÁS
    try:
        # A 'win32' backend a legjobb a Delphi-hez a JSON-öd alapján
        app = Application(backend="win32").connect(path=EXE_PATH)
        main_win = app.window(title_re=f".*{WIN_TITLE}.*")
        main_win.set_focus()
        print(f"✅ Sikeres csatlakozás: {WIN_TITLE}")
    except Exception as e:
        print(f"❌ Nem sikerült csatlakozni. Fut a Poszeidon? (Hiba: {e})")
        return

    # 3. CIKLUS
    for i in range(2, last_row + 1):
        try:
            # Adatok beolvasása
            beerkezes = str(ws.Cells(i, 1).Value or "").strip()
            szervezet = str(ws.Cells(i, 2).Value or "").strip()
            cimzett   = str(ws.Cells(i, 3).Value or "").strip()
            szamla    = str(ws.Cells(i, 4).Value or "").strip()
            sorszam   = str(ws.Cells(i, 5).Value or "").strip()
            felhaszn  = str(ws.Cells(i, 7).Value or "").strip()

            if not beerkezes: break
            print(f"[{i-1}/{last_row-1}] Feldolgozás: {szervezet}")

            # --- MŰVELETEK A JSON ALAPJÁN ---
            
            # 1. Rádiógomb kiválasztása (Szöveg alapján: 'Papíralapú' vagy 'Digitális')
            # A JSON-ben láttuk, hogy a TSDARadioButton-oknak van címe!
            try:
                main_win.child_window(title="Digitális", class_name="TSDARadioButton").click_input()
            except:
                main_win.child_window(class_name="TSDARadioButton", found_index=0).click_input()
            
            time.sleep(0.3)

            # 2. Beérkezés módja (ComboBox)
            # A JSON-ben ez az első TSDAComboBox a scrollbox-on belül
            cb_mod = main_win.child_window(class_name="TSDAComboBox", found_index=0)
            cb_mod.click_input()
            cb_mod.type_keys(f"{beerkezes}{{ENTER}}")
            time.sleep(0.5)

            # 3. Szervezet kereső gomb megnyitása
            # A JSON-ben a '...' nevű gombok közül a szervezetválasztó az első (index 0 vagy 1)
            main_win.child_window(title="...", class_name="TSDABitBtn", found_index=0).click_input()
            time.sleep(1.2)
            
            # Kereső ablakban a mező (TSDAEdit)
            # Itt egy új ablak/panel ugrik fel, az első Edit mezőt keressük
            search_box = main_win.child_window(class_name="TSDAEdit", found_index=0)
            search_box.click_input()
            search_box.type_keys(f"^a{{BACKSPACE}}{szervezet}{{ENTER}}", with_spaces=True)
            time.sleep(1.5)

            # Választ gombok (BitBtn7 és 27 helyett a szövegükre utalunk, ha van)
            # Ha nincs szöveg, marad a sorszám a JSON hiearchia alapján
            main_win.child_window(title="Választ", class_name="TSDABitBtn").click_input()
            time.sleep(0.5)
            
            # 4. Címzett és Felhasználó
            # A JSON alapján a TSDAEdit-ek sorrendje: 0: sorszám?, 1: név/felhasználó
            main_win.child_window(class_name="TSDAEdit", found_index=1).click_input()
            main_win.child_window(class_name="TSDAEdit", found_index=1).type_keys(f"^a{{BACKSPACE}}{cimzett}", with_spaces=True)

            # 5. Egyéb adatok fül (Ha BitBtn-el váltunk)
            # Keressük a 'Mentés' gombot, de előtte az adatok kitöltése
            # A JSON-ben a BitBtn37 a mentés, ez fixnek tűnik
            
            # 10. MENTÉS
            save_btn = main_win.child_window(title="Mentés", class_name="TSDABitBtn")
            if not save_btn.exists():
                 # Ha nincs 'Mentés' felirat, akkor index alapján (BitBtn37-nek felel meg kb.)
                 save_btn = main_win.child_window(class_name="TSDABitBtn", found_index=36)
            
            save_btn.click_input()
            print("...mentés...")
            time.sleep(3.5)

            # 11. Siker popup (Enter leütése)
            main_win.type_keys("{ENTER}")
            
            # 12. Visszaírás az Excelbe
            ws.Cells(i, 6).Value = "KÉSZ"

        except Exception as e:
            print(f"⚠️ Hiba a {i}. sorban: {e}")
            ws.Cells(i, 6).Value = "HIBA"
            main_win.type_keys("{ESC}") # Megpróbálunk kimenekülni a hibaablakból
            continue

    # LEZÁRÁS
    wb.Save()
    wb.Close()
    xl.Quit()
    print("✅ Folyamat befejezve!")

if __name__ == "__main__":
    run_automation()