$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$rootDir = Join-Path $scriptDir '..\..'
$pythonPath = Join-Path $rootDir '.venv\Scripts\python.exe'
if (-not (Test-Path $pythonPath)) {
    Write-Error "Virtual environment not found at '$pythonPath'"
    exit 1
}
& "$pythonPath" "$scriptDir\app.py"
