$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\pip.exe install -r requirements.txt
& .\.venv\Scripts\python.exe scripts\run_analysis.py --preflight
& .\.venv\Scripts\python.exe scripts\audit_project.py --quick
if (-not (Test-Path .git)) { git init }
git branch -M main
$remote = git remote get-url origin 2>$null
if (-not $remote) { git remote add origin 'https://github.com/Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026.git' }
git add .
git status --short
$answer = Read-Host 'Review staged files. Commit and push package to origin/main? (y/N)'
if ($answer -match '^(y|yes)$') {
  git commit -m 'Add reproducible Hyderabad urban planning research workspace'
  git push -u origin main
}
