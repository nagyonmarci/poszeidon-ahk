# Directus Flows

Az **elsődleges** skálázás és reaper logika az orchestrator Azure Function
ütemezett triggerében fut (`infra/orchestrator/function_app.py` →
`reconcile_timer`, ~60 mp). A Directus Flow opcionális, alacsony késleltetésű
"wake up" nudge, ami task létrehozásakor azonnal meghívja az orchestratort.

## Reconcile nudge Flow (opcionális)

Hozd létre a Directus admin UI-ban (Settings → Flows), majd exportáld ide
JSON-ként verziózáshoz:

- **Trigger:** Event Hook → `items.create` a `tasks` kollekción
  (vagy Schedule → `*/1 * * * *`, ha a Function timer helyett Directusból hajtod).
- **Operation:** Webhook / Request URL →
  `POST https://<function-app>.azurewebsites.net/api/scale?code=<function-key>`
  HMAC-aláírással (állíts be megosztott titkot és ellenőrizd az orchestratorban).

A reconcile-to-desired-state megközelítés robusztusabb a tiszta event-hooknál:
webhook-hiba után is önkorrigál, és a leskálázást is kezeli. Ezért a Function
timer az igazságforrás; a Flow csak gyorsítás.

## Worker role + permissions

A worker jogosultságokat NEM Flow, hanem a `directus/bootstrap_roles.py` hozza létre.
