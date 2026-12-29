@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0OpenCampus.ps1" -Play -Scene Day -Quality Economy %*
if errorlevel 1 pause
