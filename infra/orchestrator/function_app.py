"""Azure Functions belépési pont (Python v2 model).

Triggerek:
  - reconcile_timer (~60s): skálázás + reaperek (a Directus Flow helyett/mellett).
  - scale_http: a Directus Flow webhookja hívhatja azonnali "wake up"-ra.
  - manual_provision_http: kézi 1..N VM indítás (2. fázis validáció).

A tényleges logika a scaler.py / reaper.py modulokban van.
"""
import json
import logging

import azure.functions as func

import scaler
import reaper

app = func.FunctionApp()


@app.timer_trigger(schedule="0 */1 * * * *", arg_name="timer", run_on_startup=False)
def reconcile_timer(timer: func.TimerRequest):
    out = {}
    try:
        out["scale"] = scaler.reconcile()
        out["leases"] = reaper.reap_leases()
        out["stale_workers"] = reaper.reap_stale_workers()
        out["scale_down"] = scaler.scale_down_idle()
    except Exception as err:
        logging.exception("reconcile_timer hiba")
        out["error"] = str(err)
    logging.info("reconcile: %s", json.dumps(out))


@app.route(route="scale", auth_level=func.AuthLevel.FUNCTION)
def scale_http(req: func.HttpRequest) -> func.HttpResponse:
    # A Directus Flow HMAC-aláírt webhookja hívja (nudge).
    result = scaler.reconcile()
    return func.HttpResponse(json.dumps(result), mimetype="application/json")


@app.route(route="provision", auth_level=func.AuthLevel.FUNCTION)
def manual_provision_http(req: func.HttpRequest) -> func.HttpResponse:
    count = int(req.params.get("count", "1"))
    created = []
    for _ in range(count):
        # A reconcile is felskálázna, de itt explicit count-ot kérünk.
        created.append(scaler.reconcile())
    return func.HttpResponse(json.dumps({"created": created}),
                             mimetype="application/json")
