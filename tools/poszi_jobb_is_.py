import json
from pywinauto import Application

app = Application(backend="uia").connect(title="Poszeidon Érkeztetés")
dlg = app.top_window()

data = []
for child in dlg.descendants():  # Minden leszármazott
    if child.is_visible():
        status = ""
        try:
            if hasattr(child, 'get_toggle_state'):
                status = child.get_toggle_state()  # Checkbox/radio állapot
            elif child.class_name() in ['TSDARadioButton', 'TSDACheckbox']:
                status = child.legacy_properties()['State']  # Legacy state
        except:
            status = "unknown"
        
        data.append({
            "type": child.class_name(),
            "text": child.window_text(),
            "rect": f"L{child.rectangle().left},T{child.rectangle().top},R{child.rectangle().right},B{child.rectangle().bottom}",
            "visible": True,
            "state": status  # Új mező: checked/active stb.
        })

with open("elemek_allapotokkal_10.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
