import json, re

strukt = json.load(open("ablak_struktura_compact.json"))  # Teljes fa
lathato = json.load(open("lathato_elemek.json"))

matches = []
for item in lathato:
    rect_pat = re.escape(item["rect"])
    # Struktúrában keresés rect alapján
    strukt_match = [s for s in strukt if re.search(rect_pat, str(s))]
    matches.append({"lathato": item, "struktura_matches": strukt_match})

print(json.dumps(matches[:5], indent=2))  # Első 5 találat
