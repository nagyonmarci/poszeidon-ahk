# Infrastruktúra (2–3. fázis)

Azure provisioning a Windows spot worker VM-ekhez.

## Könyvtárak
- `terraform/` — baseline: resource group, vnet/subnet/NSG, Key Vault, Compute Gallery,
  user-assigned identity. State Azure Storage backenden (`backend.hcl`).
- `packer/` — golden image build (Windows + Office + Poszeidon + AHK + Python + agent +
  autologon). Compute Gallery-be publikál.
- `orchestrator/` — Azure Function: spot VM skálázás (`scaler.py`), per-worker token
  (`tokens.py`), lease + stale-worker reaper (`reaper.py`), VM CRUD (`vm.py`).

## Sorrend
1. **Terraform baseline**
   ```bash
   cd terraform
   cp backend.hcl.example backend.hcl   # töltsd ki
   terraform init -backend-config=backend.hcl
   terraform apply -var="directus_url=https://<directus>"
   ```
2. **Golden image** (Packer) — előbb töltsd ki az Office/Poszeidon telepítő lépéseket
   (`packer/scripts/install-apps.ps1`, lásd licenc-kockázat).
   ```bash
   cd packer && packer init . && packer build -var-file=worker.pkrvars.hcl windows-worker.pkr.hcl
   ```
3. **Orchestrator** (Azure Functions deploy) — a `terraform output` értékeit add meg
   app settingként (`AZURE_SUBNET_ID`, `AZURE_GALLERY_IMAGE_ID`, `AZURE_WORKER_IDENTITY_ID`,
   `KEY_VAULT_URL`, `DIRECTUS_URL`, `DIRECTUS_ADMIN_TOKEN`, `AZURE_ADMIN_PASSWORD`, …).

## Kézi provisioning teszt (2. fázis validáció)
```bash
curl -X POST "https://<function-app>.azurewebsites.net/api/provision?count=1&code=<key>"
```
A VM bootol → Poszeidonba belép → claim → fut → jelent → leáll.

## Kockázatok
A `packer/scripts/install-apps.ps1` Office/Poszeidon lépései **helyőrzők** — a szervezeti
telepítővel és licenccel kell kitölteni. Lásd `docs/ARCHITECTURE.md` kockázatok.
