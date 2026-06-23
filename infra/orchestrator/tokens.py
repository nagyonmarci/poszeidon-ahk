"""Per-worker Directus token készítés és Key Vaultba mentés.

A worker a saját Key Vault titkából (managed identity-vel) olvassa a tokenjét.
Élesben a token egy szűkített "worker" role-hoz tartozó Directus userhez kötődik.
"""
import os

import requests
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

DIRECTUS_URL = os.environ["DIRECTUS_URL"].rstrip("/")
DIRECTUS_ADMIN_TOKEN = os.environ["DIRECTUS_ADMIN_TOKEN"]
KEY_VAULT_URL = os.environ["KEY_VAULT_URL"]
WORKER_ROLE_ID = os.environ.get("DIRECTUS_WORKER_ROLE_ID", "")

_kv = SecretClient(vault_url=KEY_VAULT_URL, credential=DefaultAzureCredential())
_session = requests.Session()
_session.headers["Authorization"] = f"Bearer {DIRECTUS_ADMIN_TOKEN}"


def mint_worker_token(worker_name):
    """Létrehoz egy worker Directus usert statikus tokennel, Key Vaultba menti.

    Visszaad: (secret_name) — ezt kapja meg a VM env-ben, és ezt olvassa KV-ból.
    """
    import secrets
    token = secrets.token_urlsafe(32)
    body = {
        "first_name": "worker",
        "last_name": worker_name,
        "email": f"{worker_name}@workers.local",
        "password": secrets.token_urlsafe(24),
        "token": token,
        "status": "active",
    }
    if WORKER_ROLE_ID:
        body["role"] = WORKER_ROLE_ID
    r = _session.post(f"{DIRECTUS_URL}/users", json=body, timeout=30)
    r.raise_for_status()

    secret_name = f"worker-token-{worker_name}"
    _kv.set_secret(secret_name, token)
    return secret_name


def revoke_worker_token(worker_name):
    """Token visszavonása teardownkor (KV titok törlése)."""
    try:
        _kv.begin_delete_secret(f"worker-token-{worker_name}")
    except Exception:
        pass
