@echo off
setlocal
cd /d "%~dp0"
echo === Hyderabad research workspace setup ===
py -3.11 -m venv .venv
if errorlevel 1 goto error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto error
python scripts/run_analysis.py --preflight
python scripts/audit_project.py --quick
echo.
echo === Git setup ===
if not exist .git git init
 git branch -M main
 git remote get-url origin >nul 2>&1
if errorlevel 1 git remote add origin https://github.com/Potencial-tech/Hyderabad-GeoSpatial-Urban-Planning-2000-2026.git
 git add .
 git status --short
 echo Review the staged files. Raw datasets and credentials are ignored by .gitignore.
 set /p ANSWER=Commit and push this package to origin/main? [y/N]: 
 if /I not "%ANSWER%"=="Y" goto done
 git commit -m "Add reproducible Hyderabad urban planning research workspace"
 if errorlevel 1 echo Commit may have nothing to commit; inspect git status.
 git push -u origin main
 if errorlevel 1 goto error
 echo Push completed.
 goto done
:error
echo An error occurred. Review the command output above.
exit /b 1
:done
pause
