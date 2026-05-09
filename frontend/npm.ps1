# Run npm without needing Node in PATH (use until restart adds Node to PATH).
# Usage: .\npm.ps1 install   or   .\npm.ps1 run dev   etc.
$npm = "C:\Program Files\nodejs\npm.cmd"
if (-not (Test-Path $npm)) { $npm = "${env:ProgramFiles(x86)}\nodejs\npm.cmd" }
& $npm @args
