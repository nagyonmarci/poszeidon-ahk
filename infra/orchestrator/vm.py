"""Azure spot Windows VM létrehozás/törlés az Azure SDK-val.

Egyenként kezelt spot VM-ek (nem VMSS): a "foglalj egy taskot, majd esetleg
állj le" életciklus + per-worker regisztráció ehhez illik jobban (3. fázisban
revideálható VMSS-re, ha a churn magas).
"""
import os
import uuid

from azure.identity import DefaultAzureCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient

SUBSCRIPTION_ID = os.environ["AZURE_SUBSCRIPTION_ID"]
RESOURCE_GROUP = os.environ["AZURE_RESOURCE_GROUP"]
LOCATION = os.environ.get("AZURE_LOCATION", "westeurope")
SUBNET_ID = os.environ["AZURE_SUBNET_ID"]
GALLERY_IMAGE_ID = os.environ["AZURE_GALLERY_IMAGE_ID"]
WORKER_IDENTITY_ID = os.environ["AZURE_WORKER_IDENTITY_ID"]
VM_SIZE = os.environ.get("AZURE_VM_SIZE", "Standard_D2s_v5")
ADMIN_USERNAME = os.environ.get("AZURE_ADMIN_USERNAME", "poszadmin")

_cred = DefaultAzureCredential()
_compute = ComputeManagementClient(_cred, SUBSCRIPTION_ID)
_network = NetworkManagementClient(_cred, SUBSCRIPTION_ID)


def _new_name():
    return "posz-w-" + uuid.uuid4().hex[:8]


def create_spot_vm(directus_url, token_secret_name, key_vault_url, region,
                   admin_password):
    """Létrehoz egy spot VM-et a golden image-ből, custom-script-extension-nel.

    A custom script a per-boot konfigot végzi: KV-ból token, agent indítás.
    Visszaad: {"vm_name", "vm_id"}.
    """
    name = _new_name()

    nic = _network.network_interfaces.begin_create_or_update(
        RESOURCE_GROUP, f"{name}-nic",
        {
            "location": LOCATION,
            "ip_configurations": [{
                "name": "ipconfig1",
                "subnet": {"id": SUBNET_ID},
                "private_ip_allocation_method": "Dynamic",
            }],
        },
    ).result()

    vm_params = {
        "location": LOCATION,
        "priority": "Spot",
        "eviction_policy": "Delete",
        "billing_profile": {"max_price": -1},  # csak kapacitás miatt evictál
        "hardware_profile": {"vm_size": VM_SIZE},
        "identity": {
            "type": "UserAssigned",
            "user_assigned_identities": {WORKER_IDENTITY_ID: {}},
        },
        "storage_profile": {
            "image_reference": {"id": GALLERY_IMAGE_ID},
            "os_disk": {"create_option": "FromImage", "managed_disk": {"storage_account_type": "StandardSSD_LRS"}},
        },
        "os_profile": {
            "computer_name": name[:15],
            "admin_username": ADMIN_USERNAME,
            "admin_password": admin_password,
        },
        "network_profile": {"network_interfaces": [{"id": nic.id}]},
        "tags": {"role": "poszeidon-worker", "token_secret": token_secret_name},
    }

    vm = _compute.virtual_machines.begin_create_or_update(
        RESOURCE_GROUP, name, vm_params).result()

    # Per-boot config: a golden image startup taskja olvassa ezeket az env-tag-eket,
    # vagy a custom script extension állítja be őket.
    _compute.virtual_machine_extensions.begin_create_or_update(
        RESOURCE_GROUP, name, "configWorker",
        {
            "location": LOCATION,
            "publisher": "Microsoft.Compute",
            "type": "CustomScriptExtension",
            "type_handler_version": "1.10",
            "auto_upgrade_minor_version": True,
            "settings": {},
            "protected_settings": {
                "commandToExecute": (
                    "powershell -ExecutionPolicy Bypass -File "
                    "C:\\poszeidon\\bootstrap.ps1 "
                    f"-DirectusUrl {directus_url} "
                    f"-KeyVaultUrl {key_vault_url} "
                    f"-TokenSecret {token_secret_name} "
                    f"-Region {region}"
                )
            },
        },
    ).result()

    return {"vm_name": name, "vm_id": vm.id}


def delete_vm(vm_name):
    """Idempotens VM törlés (NIC-cel együtt)."""
    try:
        _compute.virtual_machines.begin_delete(RESOURCE_GROUP, vm_name).result()
    except Exception:
        pass
    try:
        _network.network_interfaces.begin_delete(RESOURCE_GROUP, f"{vm_name}-nic").result()
    except Exception:
        pass
