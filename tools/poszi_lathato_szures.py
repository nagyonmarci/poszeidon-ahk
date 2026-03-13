import json
with open("lathato_elemek.json", "r", encoding="utf-8") as f:
    data = json.load(f)

edit_ek = [e for e in data if "Edit" in e["type"] and e["text"].strip()]
print(json.dumps(edit_ek, indent=2, ensure_ascii=False))
