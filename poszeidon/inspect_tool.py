"""Ablakstruktúra-dump — a tools/ablak_struktura.py utódja.

Kimenet:
  - lapos táblázat a konzolra AHK-stílusú (1-ALAPÚ) ClassNN-nel, hogy az
    eredmény közvetlenül összevethető legyen a controls.txt-vel és
    bemásolható legyen a controlmap.py Ctl.from_classnn() hívásaiba;
  - opcionálisan teljes fa JSON-ba (--out).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


def flat_controls(tree: dict) -> list[dict]:
    """Fa -> lapos lista, ClassNN az osztályonkénti előfordulás-számlálóból
    (1-alapú, AHK-kompatibilis)."""
    counter: Counter[str] = Counter()
    rows: list[dict] = []

    def walk(node: dict):
        cls = node.get("class_name", "")
        if cls:
            counter[cls] += 1
            rows.append({
                "classnn": f"{cls}{counter[cls]}",
                "class_name": cls,
                "title": node.get("title", ""),
                "visible": node.get("visible", False),
                "rect": node.get("rect", ""),
            })
        for child in node.get("children", []):
            walk(child)

    for child in tree.get("children", []):
        walk(child)
    return rows


def print_flat_table(rows: list[dict], only_visible: bool = False) -> None:
    print(f"{'ClassNN':<28} {'Látható':<8} {'Felirat':<40} Rect")
    print("-" * 110)
    for r in rows:
        if only_visible and not r["visible"]:
            continue
        title = (r["title"] or "")[:38]
        print(f"{r['classnn']:<28} {'igen' if r['visible'] else 'nem':<8} "
              f"{title:<40} {r['rect']}")


def run_inspect(args, config, log) -> int:
    """CLI belépési pont — csak Windowson, élő app ellen."""
    from .app import PoszeidonApp
    from .backend import Win32Backend
    from .controlmap import MAIN_TITLE_RE

    backend = Win32Backend()
    app = PoszeidonApp(backend, config, log)
    app.connect()

    if args.title_re and args.title_re != MAIN_TITLE_RE:
        window = app.wait_window_title_re(args.title_re, timeout=10.0)
    else:
        window = app.main_window

    log.info("Struktúra-dump: %r (mélység: %d)", window.title(), args.depth)
    tree = window.children_tree(depth=args.depth)
    rows = flat_controls(tree)
    print_flat_table(rows, only_visible=args.only_visible)
    print(f"\nÖsszesen: {len(rows)} kontroll")

    if args.out:
        out = Path(args.out)
        out.write_text(json.dumps(tree, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        print(f"Teljes fa mentve: {out}")
    return 0


def run_validate(args, config, log) -> int:
    """A workflow kontroll-térképének ellenőrzése élő app ellen."""
    from .app import PoszeidonApp
    from .backend import Win32Backend
    from .workflows import WORKFLOWS

    wf_cls = WORKFLOWS[args.workflow]
    screen = wf_cls.screen

    backend = Win32Backend()
    app = PoszeidonApp(backend, config, log)
    app.connect()

    missing = 0
    print(f"{'Név':<24} {'ClassNN':<24} Állapot")
    print("-" * 60)
    for name, ctl in sorted(screen.controls.items()):
        bound = app.bind(ctl)
        found = bound.exists(timeout=1.0)
        if not found:
            missing += 1
        print(f"{name:<24} {ctl.classnn():<24} "
              f"{'FOUND' if found else 'MISSING'}")
    print(f"\n{len(screen.controls) - missing} FOUND, {missing} MISSING")
    if missing:
        print("Tipp: futtasd a 'poszeidon inspect'-et az adott képernyőn, "
              "és frissítsd a controlmap.py bejegyzéseit.")
    return 1 if missing else 0
