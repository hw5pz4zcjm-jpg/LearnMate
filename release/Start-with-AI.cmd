@echo off
powershell.exe -NoProfile -File "%~dp0Start-LearnMate.ps1" -Ai %*
if errorlevel 1 (pause & exit /b 1)
