import json
import re
from difflib import SequenceMatcher
from collections import defaultdict

def parse_structura_compact(file_path):
    """Parse ablak_struktura_compact.json -> {controlid: {class_name, rect, text}}"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    elements = []
    # Regex: classnameXXX,controlid123456,rectangle...,texts...,isvisible...
    pattern = r'classname([^,]+),controlid(\d+).*?rectangle([^,]+).*?(?:texts([^,]*))?.*?isvisible(true|false)'
    matches = re.finditer(pattern, content, re.DOTALL)
    
    for m in matches:
        classname, controlid, rect_raw, texts, visible = m.groups()
        elements.append({
            'controlid': int(controlid),
            'classname': classname,
            'rectangle': rect_raw.strip(),
            'texts': texts.strip() if texts else '',
            'visible': visible == 'true'
        })
    return {e['controlid']: e for e in elements}

def parse_lathato_json(file_path):
    """Parse elemek_allapotokkal.json -> {rect: {type, text, state}}"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return {item['rect']: item for item in data if item.get('visible', True)}

def rect_to_tuple(rect_str):
    """L810,T240,R1229,B300 -> (810,240,1229,300)"""
    nums = re.findall(r'(\d+)', rect_str)
    return tuple(map(int, nums[:4])) if len(nums) >= 4 else None

def rect_similarity(r1, r2):
    """0-1 similarity, tolerancia 15px"""
    t1, t2 = rect_to_tuple(r1), rect_to_tuple(r2)
    if not t1 or not t2: return 0
    l1,t1y,r1,b1 = t1
    l2,t2y,r2,b2 = t2
    max_diff = 15
    return sum(max(0, 1 - abs(a-b)/max_diff) for a,b in [(l1,l2),(t1y,t2y),(r1,r2),(b1,b2)]) / 4

def match_struct_to_lathato(struct_dict, lathato_dict):
    """Fő matching: controlid -> lathato rect/state"""
    matches = []
    struct_rects = defaultdict(list)
    
    # Először rect alapján csoportosít struct elemeket
    for cid, s_elem in struct_dict.items():
        for l_rect, l_elem in lathato_dict.items():
            sim = rect_similarity(s_elem['rectangle'], l_rect)
            if sim > 0.7:  # 70% rect egyezés
                struct_rects[l_rect].append((cid, sim, s_elem))
    
    for l_rect, candidates in struct_rects.items():
        if candidates:
            # Legjobb control_id választás (legmagasabb sim + type egyezés)
            best = max(candidates, key=lambda x: x[1] + (1 if x[2]['classname'] == lathato_dict[l_rect]['type'] else 0))
            cid, sim, s_elem = best
            matches.append({
                'controlid': cid,
                'lathato_rect': l_rect,
                'struct_rect': s_elem['rectangle'],
                'type_match': s_elem['classname'] == lathato_dict[l_rect]['type'],
                'text': lathato_dict[l_rect].get('text', ''),
                'state': lathato_dict[l_rect].get('state', 'unknown'),
                'similarity': sim,
                'confidence': 'high' if sim > 0.9 else 'medium'
            })
    
    return sorted(matches, key=lambda x: x['similarity'], reverse=True)

# === HASZNÁLAT ===
if __name__ == "__main__":
    struct = parse_structura_compact("ablak_struktura_compact.json")
    lathato = parse_lathato_json("elemek_allapotokkal.json")
    
    matches = match_struct_to_lathato(struct, lathato)
    
    print(f"📊 ÖSSZES: {len(matches)} match")
    print(f"✅ High confidence: {sum(1 for m in matches if m['confidence']=='high')}")
    
    # Mentés JSON-ba
    with open("controlid_mapping.json", "w", encoding="utf-8") as f:
        json.dump({
            "summary": {"total_matches": len(matches), "high_conf": sum(1 for m in matches if m['confidence']=='high')},
            "mapping": matches,
            "radio_checkbox": [m for m in matches if m['type_match'] and m['state'] != 'unknown']
        }, f, indent=2, ensure_ascii=False)
    
    print("💾 Mentve: controlid_mapping.json")
    print("\n🔍 Példák radio/check:")
    for m in matches[:5]:
        print(f"  ID:{m['controlid']} '{m['text']}' state={m['state']} ({m['confidence']})")
