# Worker agent

Python híd a Directus backend és az AHK workflow-k között. A VM-en fut (vagy az 1.
fázisban a fejlesztői gépen), lehúz egy taskot, Excelbe írja az input sort, lefuttatja
a megfelelő `run_*.ahk`-t felügyelet nélküli módban, visszaolvassa az eredményt, és
jelenti a Directusnak.

## Fájlok
- `agent.py` — fő hurok (register → claim → run → report → loop, heartbeat).
- `directus_client.py` — REST: atomi claim (CAS), lease renew, results, file upload.
- `excel_io.py` — input xlsx materializálás + eredmény olvasás (openpyxl).
- `ahk_runner.py` — `AutoHotkey.exe run_*.ahk /unattended` indítás + watchdog.
- `azure_events.py` — spot eviction figyelés (IMDS Scheduled Events; 2. fázis).
- `config.py` — env / Key Vault konfiguráció, perzisztens worker GUID.
- `enqueue.py` — teszt segéd taskok felviteléhez.

## Helyi futtatás (1. fázis, Windows dev gép)
```powershell
pip install -r agent\requirements.txt
$env:DIRECTUS_URL = "http://localhost:8055"
$env:DIRECTUS_TOKEN = "<directus static token>"
$env:SKIP_POSZEIDON_BRINGUP = "1"   # feltételezi, hogy a Poszeidon már fut
$env:AHK_EXE = "C:\Program Files\AutoHotkey\v2\AutoHotkey.exe"
python agent\agent.py
```

Task felvitele másik ablakból:
```powershell
python agent\enqueue.py iktatas_helyben '{"NyomtatasiNev":"Teszt","IratTargya":"Proba"}'
```

## Fontos környezeti változók
| Változó | Jelentés |
|---------|----------|
| `DIRECTUS_URL` / `DIRECTUS_TOKEN` | Directus elérés + token (1. fázis közös token) |
| `KEY_VAULT_URL` / `DIRECTUS_TOKEN_SECRET` | 2. fázis: token Key Vaultból managed identity-vel |
| `SUPPORTED_WORKFLOWS` | vesszős lista, mely workflow kulcsokat dolgoz fel (üres = mind) |
| `POSZEIDON_REPO_DIR` | a repo gyökere (ahol a `run_*.ahk` van) |
| `AHK_EXE` | AutoHotkey v2 futtatható elérése |
| `LEASE_SECONDS` / `POLL_INTERVAL` / `HEARTBEAT_INTERVAL` | időzítések |
