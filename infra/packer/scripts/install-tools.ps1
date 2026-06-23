# AutoHotkey v2 + Python + a poszeidon-ahk repo (lib/, workflows/, run_*.ahk, agent/).
$ErrorActionPreference = "Stop"

Write-Host "== AutoHotkey v2 telepítése =="
$ahkUrl = "https://www.autohotkey.com/download/ahk-v2.exe"
$ahkInstaller = "$env:TEMP\ahk-v2.exe"
Invoke-WebRequest -Uri $ahkUrl -OutFile $ahkInstaller
Start-Process -FilePath $ahkInstaller -ArgumentList "/silent" -Wait

Write-Host "== Python telepítése =="
$pyUrl = "https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe"
$pyInstaller = "$env:TEMP\python.exe"
Invoke-WebRequest -Uri $pyUrl -OutFile $pyInstaller
Start-Process -FilePath $pyInstaller -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1" -Wait

Write-Host "== Repo + agent kihelyezése C:\poszeidon =="
New-Item -ItemType Directory -Force -Path "C:\poszeidon" | Out-Null
# Élesben: git clone vagy release-zip letöltés. Itt a build-context tartalmát várjuk.
# git clone https://github.com/nagyonmarci/poszeidon-ahk.git C:\poszeidon\repo

Write-Host "== Python agent függőségek =="
& "C:\Program Files\Python312\python.exe" -m pip install -r C:\poszeidon\repo\agent\requirements.txt
