# Autologon + startup task konfigurálása.
# Az AHK GUI automatizáció (ControlClick/Send) és az Excel COM INTERAKTÍV,
# feloldott desktop munkamenetet igényel -> a VM autologon-nal indul, és a
# bejelentkezés után automatikusan elindul a per-boot bootstrap.
$ErrorActionPreference = "Stop"

$user = "poszadmin"
$winlogon = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon"

Write-Host "== Autologon bekapcsolása =="
Set-ItemProperty $winlogon "AutoAdminLogon" "1"
Set-ItemProperty $winlogon "DefaultUserName" $user
# A jelszót a per-boot bootstrap állítja be Key Vaultból (NE égesd image-be).
# Set-ItemProperty $winlogon "DefaultPassword" "<runtime-ben>"

Write-Host "== Képernyőzár / energiagazdálkodás kikapcsolása =="
powercfg /change monitor-timeout-ac 0
powercfg /change standby-timeout-ac 0
# Ne zárolódjon a munkamenet:
Set-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\Personalization" "NoLockScreen" 1 -ErrorAction SilentlyContinue

Write-Host "== Startup task: bootstrap.ps1 a bejelentkezés után =="
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-ExecutionPolicy Bypass -File C:\poszeidon\bootstrap.ps1"
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -RunLevel Highest -LogonType Interactive
Register-ScheduledTask -TaskName "PoszeidonAgentBootstrap" -Action $action `
    -Trigger $trigger -Principal $principal -Force
