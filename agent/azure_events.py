"""Azure Scheduled Events (spot eviction) figyelése az IMDS végponton.

A 2. fázistól aktív. A VM ~30 mp-cel az eviction előtt értesítést kap a
http://169.254.169.254/metadata/scheduledevents végponton; ekkor a worker
leállítja a lease-renew-t, visszateszi a taskot pending-re, és ACK-olja az eseményt.
"""
import json
import urllib.request

IMDS_URL = "http://169.254.169.254/metadata/scheduledevents?api-version=2020-07-01"
EVICTION_TYPES = {"Preempt", "Terminate", "Reboot", "Redeploy"}


def _request(method, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(IMDS_URL, data=data, method=method,
                                 headers={"Metadata": "true"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


def poll_events(vm_name=None):
    """Visszaadja az aktív eviction-jellegű eseményeket erre a VM-re.

    Hálózati hiba esetén üres listát ad (pl. 1. fázis, nem-Azure környezet).
    """
    try:
        doc = _request("GET")
    except Exception:
        return []
    out = []
    for ev in doc.get("Events", []):
        if ev.get("EventType") not in EVICTION_TYPES:
            continue
        resources = ev.get("Resources", [])
        if vm_name and resources and vm_name not in resources:
            continue
        out.append(ev)
    return out


def ack_event(event_id):
    """ACK egy eseményt, hogy az Azure azonnal megkezdhesse a karbantartást."""
    try:
        _request("POST", {"StartRequests": [{"EventId": event_id}]})
        return True
    except Exception:
        return False
