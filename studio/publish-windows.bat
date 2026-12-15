@echo off
cd /d "%~dp0"
echo This will publish allowlisted source code ONLY to the public Samadritaacharya/Kinora repository.
echo No photos, videos, model weights, credentials or runtime files will be copied.
choice /M "Publish source to GitHub"
if errorlevel 2 exit /b 0
where py >nul 2>nul
if errorlevel 1 (python publish.py --push) else (py -3 publish.py --push)
pause
