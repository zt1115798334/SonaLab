$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
Set-Location backend

$hostPythonVersion = & python -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
if ($LASTEXITCODE -ne 0) {
    throw "Python was not found. Install Python 3.14.8 and add it to PATH."
}
if ($hostPythonVersion -ne "3.14.8") {
    throw "SonaLab local development expects Python 3.14.8; found $hostPythonVersion."
}

if (Test-Path ".venv") {
    $venvVersion = & .\.venv\Scripts\python.exe -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
    if ($venvVersion -ne "3.14.8") {
        Write-Host "Existing .venv uses Python $venvVersion; recreating it with Python 3.14.8."
        Remove-Item -Recurse -Force ".venv"
    }
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\pip.exe install -r requirements.txt
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
