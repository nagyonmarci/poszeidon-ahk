"""Agent konfiguráció.

Az értékek környezeti változókból jönnek (1. fázis), a 2. fázisban a token
Azure Key Vaultból, managed identity-vel (lásd load_token()).
"""
import os
import socket
import uuid
from pathlib import Path

# A repo gyökere (ahol a run_*.ahk és a lib/ van). Alapból az agent/ szülője.
REPO_DIR = Path(os.environ.get("POSZEIDON_REPO_DIR",
                               Path(__file__).resolve().parent.parent))

# Perzisztens worker GUID — a VM újraindítása után is ugyanaz marad.
WORKER_ID_FILE = Path(os.environ.get("WORKER_ID_FILE", REPO_DIR / ".worker_id"))

AGENT_VERSION = "0.1.0"


class Config:
    def __init__(self):
        self.directus_url = os.environ.get("DIRECTUS_URL", "http://localhost:8055").rstrip("/")
        self.directus_token = self._load_token()
        self.region = os.environ.get("WORKER_REGION", "local")
        self.vm_size = os.environ.get("WORKER_VM_SIZE", "")
        # Melyik workflow kulcsokat tudja ez a worker feldolgozni (üres = mind).
        supported = os.environ.get("SUPPORTED_WORKFLOWS", "").strip()
        self.supported_workflows = [s.strip() for s in supported.split(",") if s.strip()]

        # AHK futtatás
        self.ahk_exe = os.environ.get("AHK_EXE", r"C:\Program Files\AutoHotkey\v2\AutoHotkey.exe")
        self.repo_dir = REPO_DIR

        # Időzítések (másodperc)
        self.poll_interval = float(os.environ.get("POLL_INTERVAL", "10"))
        self.lease_seconds = int(os.environ.get("LEASE_SECONDS", "300"))
        self.lease_renew_interval = int(os.environ.get("LEASE_RENEW_INTERVAL", "60"))
        self.heartbeat_interval = int(os.environ.get("HEARTBEAT_INTERVAL", "30"))

        # Poszeidon process (ezt az agent indítja/felügyeli a VM-en)
        self.poszeidon_exe = os.environ.get("POSZEIDON_EXE", "")
        self.skip_poszeidon_bringup = os.environ.get("SKIP_POSZEIDON_BRINGUP", "0") == "1"

        self.worker_id = self._load_or_create_worker_id()
        self.vm_name = os.environ.get("AZURE_VM_NAME", socket.gethostname())

    def _load_token(self):
        token = os.environ.get("DIRECTUS_TOKEN", "")
        if token:
            return token
        # 2. fázis: Key Vaultból
        kv_url = os.environ.get("KEY_VAULT_URL")
        secret_name = os.environ.get("DIRECTUS_TOKEN_SECRET")
        if kv_url and secret_name:
            from azure.identity import DefaultAzureCredential
            from azure.keyvault.secrets import SecretClient
            client = SecretClient(vault_url=kv_url, credential=DefaultAzureCredential())
            return client.get_secret(secret_name).value
        return ""

    def _load_or_create_worker_id(self):
        forced = os.environ.get("WORKER_ID")
        if forced:
            return forced
        if WORKER_ID_FILE.exists():
            return WORKER_ID_FILE.read_text(encoding="utf-8").strip()
        wid = str(uuid.uuid4())
        try:
            WORKER_ID_FILE.write_text(wid, encoding="utf-8")
        except OSError:
            pass
        return wid
