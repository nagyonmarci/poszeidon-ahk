#!/usr/bin/env python3
"""Teszt segéd: task(ok) felvitele a Directus queue-ba.

Egy sor felvitele:
    DIRECTUS_URL=... DIRECTUS_TOKEN=... \
    python enqueue.py iktatas_helyben '{"NyomtatasiNev":"Teszt","IratTargya":"Proba"}'

Több sor egy JSON fájlból (lista a payloadokból):
    python enqueue.py iktatas_helyben --file rows.json
"""
import argparse
import json
import os

from directus_client import DirectusClient


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow_key")
    ap.add_argument("payload", nargs="?", help="JSON payload egy sorhoz")
    ap.add_argument("--file", help="JSON fájl: payload lista")
    ap.add_argument("--priority", type=int, default=0)
    args = ap.parse_args()

    client = DirectusClient(
        os.environ.get("DIRECTUS_URL", "http://localhost:8055"),
        os.environ["DIRECTUS_TOKEN"],
    )

    wf = next((w for w in client.get_workflow_types()
               if w["key"] == args.workflow_key), None)
    if not wf:
        raise SystemExit(f"Ismeretlen workflow kulcs: {args.workflow_key}")

    if args.file:
        payloads = json.loads(open(args.file, encoding="utf-8").read())
    elif args.payload:
        payloads = [json.loads(args.payload)]
    else:
        raise SystemExit("Adj meg payloadot vagy --file kapcsolót.")

    for p in payloads:
        task = client.create_task(wf["id"], p, priority=args.priority,
                                  max_attempts=(wf.get("max_retries") or 2) + 1)
        print(f"+ task {task['id']}  ({args.workflow_key})")


if __name__ == "__main__":
    main()
