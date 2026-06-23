# Microsoft Office (desktop) + Poszeidon kliens telepítése.
#
# FIGYELEM (lásd a terv "kockázatok" szakaszát):
#  - Office: valódi licencelt DESKTOP Office kell (nem web). Az Office Deployment
#    Tool-lal (setup.exe /configure config.xml) telepíthető, de a LICENC/aktiválás
#    a szervezet előfizetésétől függ.
#  - Poszeidon: a kliens telepítője a szervezettől származik, és a golden image-be
#    ágyazása JOGI/TECHNIKAI egyeztetést igényel a gyártóval. Per-seat licenc N
#    efemer spot instance-szal ütközhet -> egyeztetni a 2. fázis előtt.
$ErrorActionPreference = "Stop"

Write-Host "== Office telepítés (Office Deployment Tool) =="
# Példa (töltsd ki a config.xml-t és a forrást):
# Start-Process "C:\odt\setup.exe" -ArgumentList "/configure C:\odt\config.xml" -Wait

Write-Host "== Poszeidon kliens telepítés =="
# Példa (szervezeti telepítő):
# Start-Process "C:\install\poszeidon-setup.exe" -ArgumentList "/S" -Wait

Write-Host "FIGYELEM: az Office és Poszeidon telepítő lépések helyőrzők — töltsd ki a szervezeti forrással és licenccel."
