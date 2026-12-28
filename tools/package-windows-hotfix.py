import pathlib
import zipfile

outer = next(pathlib.Path("old-artifact").glob("*.zip"))
package = pathlib.Path("Telegram-windows-x86_64.zip")
with zipfile.ZipFile(outer) as archive:
    nested_names = [name for name in archive.namelist() if name.lower().endswith(".zip")]
    if nested_names:
        package.write_bytes(archive.read(nested_names[0]))
    else:
        # gh run download has already unpacked the Actions artifact.
        candidates = list(pathlib.Path("old-artifact").rglob("*.zip"))
        if not candidates:
            raise RuntimeError("The downloaded artifact does not contain a portable ZIP.")
        package.write_bytes(candidates[0].read_bytes())
patched = package.with_suffix(".patched.zip")

config = b'{\n  "apiId": "PASTE_API_ID_HERE",\n  "apiHash": "PASTE_API_HASH_HERE"\n}\n'
bat = b'@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start Telegram.ps1"\r\n'
ps1 = """$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$credentials = Get-Content -LiteralPath (Join-Path $root 'api-credentials.json') -Raw | ConvertFrom-Json
if ([string]::IsNullOrWhiteSpace([string]$credentials.apiId) -or [string]$credentials.apiId -eq 'PASTE_API_ID_HERE' -or
    [string]::IsNullOrWhiteSpace([string]$credentials.apiHash) -or [string]$credentials.apiHash -eq 'PASTE_API_HASH_HERE') {
    throw 'Open api-credentials.json and fill in the API ID and API Hash from my.telegram.org/apps.'
}
$env:TELEGRAM_API_ID = [string]$credentials.apiId
$env:TELEGRAM_API_HASH = [string]$credentials.apiHash
Push-Location $root
try {
    & (Join-Path $root 'Telegram.exe')
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
"""
with zipfile.ZipFile(package) as source, zipfile.ZipFile(patched, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as target:
    for item in source.infolist():
        target.writestr(item, source.read(item.filename))
    root = "Telegram-windows-x86_64/"
    target.writestr(root + "api-credentials.json", config)
    target.writestr(root + "Start Telegram.bat", bat)
    target.writestr(root + "Start Telegram.ps1", ps1.encode("utf-8"))
patched.replace(package)
print("Created portable package with an environment-based launcher and editable credential file.")
