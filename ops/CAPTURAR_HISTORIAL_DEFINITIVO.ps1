# Descarga el historial definitivo (~30 sesiones) de GEX Activity de todo el universo de tmad.app y lo sube a una release
# PRIVADA de tmad-dual-bot. Solo lectura sobre tmad.app; usa la sesion del bot. No toca el bot ni sus bases.
# Uso: powershell -ExecutionPolicy Bypass -File .\CAPTURAR_HISTORIAL_DEFINITIVO.ps1
param(
    [string]$InstallRoot = "C:\Users\Administrator\Desktop\TMAD_Dual_Bot_OneClick",
    [string]$Repo = "SMS-Server-Bots/tmad-dual-bot",
    [string]$Tag = "tmad-historial-definitivo"
)
$ErrorActionPreference = "Continue"
$py = Join-Path $InstallRoot "04_RUNTIME\venvs\data_bot\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "No encuentro el Python del Data Bot: $py" }
$env:PYTHONIOENCODING = "utf-8"
$out = Join-Path $env:TEMP ("tmad_historial_" + (Get-Date -Format "yyyyMMdd_HHmm"))
& $py (Join-Path $PSScriptRoot "historial_definitivo_fetch.py") --install-root $InstallRoot --out $out 2>&1 | ForEach-Object { "$_" }
& gh release view $Tag --repo $Repo 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    & gh release create $Tag --repo $Repo --prerelease --latest=false --title "Historial definitivo GEX Activity (privado)" --notes "Etiqueta definitiva por sesion, ~30 sesiones por descarga. Sin cookies." 2>&1 | Out-Null
}
$files = @(Get-ChildItem -LiteralPath $out -File -ErrorAction SilentlyContinue)
if ($files.Count -eq 0) { Write-Host "No se genero ningun archivo en $out"; exit 1 }
foreach ($f in $files) {
    & gh release upload $Tag $f.FullName --repo $Repo --clobber 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Host ("SUBIDO {0} ({1:N0} KB)" -f $f.Name, ($f.Length / 1KB)) } else { Write-Host "FALLO al subir $($f.Name); se conserva en $out" }
}
Write-Host "FIN"
