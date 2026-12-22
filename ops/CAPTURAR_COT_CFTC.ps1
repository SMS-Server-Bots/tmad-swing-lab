# Descarga el COT de la CFTC (datos publicos) y lo sube a la release cot-cftc del laboratorio. No toca el bot ni sus bases.
# Uso: powershell -ExecutionPolicy Bypass -File .\CAPTURAR_COT_CFTC.ps1
param([string]$Python = "python", [string]$Repo = "SMS-Server-Bots/tmad-swing-lab", [string]$Tag = "cot-cftc")
$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$out = Join-Path $env:TEMP ("cot_cftc_" + (Get-Date -Format "yyyyMMdd_HHmm"))
& $Python (Join-Path $PSScriptRoot "cot_cftc_fetch.py") --out $out 2>&1 | ForEach-Object { "$_" }
$files = @(Get-ChildItem -LiteralPath $out -Filter "*.zip" -File -ErrorAction SilentlyContinue)
if ($files.Count -eq 0) { Write-Host "No se descargo ningun archivo"; exit 1 }
& gh release view $Tag --repo $Repo 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { & gh release create $Tag --repo $Repo --prerelease --latest=false --title "COT de la CFTC (publico)" --notes "Informes COT semanales, solo futuros." 2>&1 | Out-Null }
foreach ($f in $files) {
    & gh release upload $Tag $f.FullName --repo $Repo --clobber 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Host "SUBIDO $($f.Name)" } else { Write-Host "FALLO al subir $($f.Name); se conserva en $out" }
}
Write-Host "FIN"
