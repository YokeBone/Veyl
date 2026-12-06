$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) { $pyCmd = Get-Command py -ErrorAction SilentlyContinue }
if (-not $pyCmd) { throw "Python 3.10+ not found. Please install from https://www.python.org/" }
$py = $pyCmd.Source

$ico = "$root\assets\veyl.ico"
$iconArgs = @()
if (Test-Path $ico) { $iconArgs = @("--icon", $ico) }

& $py -m PyInstaller `
    --onefile `
    --noconsole `
    --name "Veyl" `
    @iconArgs `
    --add-data "$root\assets;assets" `
    --collect-all customtkinter `
    --paths "$root" `
    --distpath "$root\dist" `
    --workpath "$root\build" `
    --specpath "$root\build" `
    "$root\src\app.py"

$exe = "$root\dist\Veyl.exe"
if (-not (Test-Path $exe)) { throw "Build failed: $exe not found." }

Copy-Item $exe "$root\Veyl.exe" -Force
Remove-Item "$root\build","$root\dist" -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "Build ready: $root\Veyl.exe" -ForegroundColor Green
Get-Item "$root\Veyl.exe" | Select-Object FullName, Length
