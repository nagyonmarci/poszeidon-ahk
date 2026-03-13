import json
from pywinauto import Application

app = Application(backend="win32").connect(title="Poszeidon Érkeztetés")
dlg = app.top_window()
visible_children = dlg.children(visible_only=True)  # Itt működik!
data = []
for child in visible_children:
    rect = child.rectangle()
    data.append({
        "type": child.class_name(),
        "text": child.window_text(),
        "rect": f"L{rect.left},T{rect.top},R{rect.right},B{rect.bottom}",
        "visible": True
    })

with open("lathato_elemek.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print(json.dumps(data, indent=2, ensure_ascii=False))  # Konzolra is
print(f"{len(data)} látható elem mentve.")