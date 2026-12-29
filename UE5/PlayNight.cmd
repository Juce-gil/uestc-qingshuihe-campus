@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0OpenCampus.ps1" -Play -Scene Night %*
if errorlevel 1 pause
