# Elosztott Poszeidon automatizáció — architektúra

A `poszeidon-ahk` eredetileg egy gépen futó AutoHotkey automatizáció. Ez a dokumentum
azt az elosztott rendszert írja le, amelyben egy **Directus** backend osztja ki a
feladatokat **Azure Windows spot VM**-eknek, amelyeket igény szerint épít fel.

```
feladat felvitel ─► Directus (Postgres) ── tasks / workers / results / workflow_types
                       │  ütemezett reconcile (Azure Function timer ~60s)
                       ▼
                Orchestrator (Azure Function)
                       │  Azure SDK: N spot VM golden image-ből
                       │  per-worker token → Key Vault
                       ▼
   spot VM boot ─► Python agent ─► claim task (atomi CAS) ─► Excel materializálás
                       │            ─► AutoHotkey.exe run_*.ahk /unattended
                       │            ─► eredmény Excel (openpyxl)
                       └────────────► POST results + PATCH task done/failed
```

## Alapelv: az AHK marad "buta" GUI-robot

A Poszeidon GUI + Excel COM **interaktív, feloldott desktop munkamenetet** igényel
(`lib/PoszeidonWindow.ahk`). Ezért minden elosztási logika a **Python agentben** van;
az AHK csak Excelből olvas és Excelbe ír, ahogy eddig. Az egyetlen AHK-változás a
**felügyelet nélküli mód** (`/unattended /mode=`, lásd `lib/Cli.ahk`, `lib/BaseFSM.ahk`),
ami kihagyja a `MsgBox`-okat és kilépési kóddal lép ki (0=OK, 2=sor-hiba, 3=setup hiba).

## Komponensek

| Réteg | Hely | Felelősség |
|-------|------|-----------|
| AHK workflow | `lib/`, `workflows/`, `run_*.ahk` | Poszeidon GUI vezérlés, Excel I/O (változatlan) |
| Adatmodell | `directus/` | tasks/workers/results/workflow_types kollekciók, worker role |
| Worker agent | `agent/` | claim → Excel → AHK → eredmény visszajelentés |
| Provisioning | `infra/terraform/` | RG, hálózat, Key Vault, Compute Gallery, identitás |
| Golden image | `infra/packer/` | Windows + Office + Poszeidon + AHK + Python + agent + autologon |
| Orchestrator | `infra/orchestrator/` | spot VM skálázás, per-worker token, lease/stale reaper |

## Task életciklus

```
pending --claim(CAS)--> assigned --run--> running --+--> done
   ^                                                 +--> failed -> requeue (backoff) -> pending
   |                                                 +--> dead (attempts >= max)
   +-- lease reaper (lease_expires_at < now) --------+
                                                     +--> evicted (spot) -> pending
```

Az **atomi claim** optimista compare-and-swap: a `PATCH tasks/{id}` a `status=pending`
őrhöz kötött; ha 0 sort érint, a worker elvesztette a versenyt (`agent/directus_client.py:claim`).
A **lease reaper** (`infra/orchestrator/reaper.py`) teszi a spot-evictiont öngyógyítóvá:
az evictált VM abbahagyja a lease-renew-t, a task automatikusan újrasorolódik.

## Fázisok

- **0. fázis** — AHK felügyelet nélküli mód (kész: `lib/Cli.ahk`, `lib/BaseFSM.ahk`).
- **1. fázis** — Directus adatmodell + helyi agent (`directus/`, `agent/`).
- **2. fázis** — Azure provisioning, golden image, per-worker token (`infra/`).
- **3. fázis** — autoskálázás, eviction kezelés, reaperek (`infra/orchestrator/`, `azure_events.py`).

## Fő kockázatok

1. **Poszeidon licenc + telepítés cloud VM-en** — egyeztetés a gyártóval a 2. fázis előtt.
2. **Hálózat Azure → Poszeidon szerver** — VPN/ExpressRoute + tűzfal; latency feszíti a `lib/Timing.ahk`-t.
3. **Interaktív munkamenet** — autologon (biztonsági kompromisszum), nincs képernyőzár.
4. **Spot eviction futás közben** — sor szintű task + crash-resume + lease reaper.
5. **Excel/COM** — valódi desktop Office; az eredményolvasás openpyxl-lel (nem COM).

Részletek: a `/.claude/plans/` jóváhagyott terve, illetve az egyes komponensek README-i.
