# Per-boot worker bootstrap. C:\poszeidon\bootstrap.ps1 helyre kerül a golden image-ben.
#
# Két módon hívódik:
#  1) Provisioning-kor a CustomScriptExtension (SYSTEM), paraméterekkel ->
#     elmenti a konfigot és beállítja az autologon jelszót KV-ból.
#  2) Bejelentkezéskor a Scheduled Task (interaktív user, paraméter nélkül) ->
#     elindítja a Poszeidont és a Python agentet.
param(
    [string]$DirectusUrl = "",
    [string]$KeyVaultUrl = "",
    [string]$TokenSecret = "",
    [string]$Region = ""
)
$ErrorActionPreference = "Stop"
$cfgPath = "C:\poszeidon\worker.json"

function Get-KvSecret($vaultUrl, $name) {
    # Managed identity access token az IMDS-en keresztül.
    $imds = "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://vault.azure.net"
    $tok = (Invoke-RestMethod -Uri $imds -Headers @{Metadata = "true"}).access_token
    $u = "$vaultUrl/secrets/$name?api-version=7.4"
    return (Invoke-RestMethod -Uri $u -Headers @{Authorization = "Bearer $tok"}).value
}

if ($DirectusUrl -ne "") {
    # 1) Provisioning fázis: konfig mentése.
    @{ DirectusUrl = $DirectusUrl; KeyVaultUrl = $KeyVaultUrl
       TokenSecret = $TokenSecret; Region = $Region } |
        ConvertTo-Json | Set-Content -Path $cfgPath -Encoding UTF8

    # Autologon jelszó beállítása KV-ból (admin jelszó titka).
    try {
        $pw = Get-KvSecret $KeyVaultUrl "worker-admin-password"
        $winlogon = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"
        Set-ItemProperty $winlogon "DefaultPassword" $pw
    } catch { Write-Host "Autologon jelszó beállítás kihagyva: $_" }
    Write-Host "Provisioning konfig elmentve."
    exit 0
}

# 2) Interaktív bejelentkezés: token + Poszeidon + agent.
$cfg = Get-Content $cfgPath -Raw | ConvertFrom-Json
$token = Get-KvSecret $cfg.KeyVaultUrl $cfg.TokenSecret

$env:DIRECTUS_URL = $cfg.DirectusUrl
$env:DIRECTUS_TOKEN = $token
$env:WORKER_REGION = $cfg.Region
$env:POSZEIDON_REPO_DIR = "C:\poszeidon\repo"
$env:AHK_EXE = "C:\Program Files\AutoHotkey\v2\AutoHotkey.exe"

Write-Host "== Poszeidon indítása =="
# Élesben: a kliens indítása + login (stored creds / readiness AHK).
# Start-Process "C:\Program Files\Poszeidon\Poszeidon.exe"

Write-Host "== Python agent indítása =="
& "C:\Program Files\Python312\python.exe" "C:\poszeidon\repo\agent\agent.py"
