@echo off
pushd "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0OpenCampus.ps1" -Scene Dusk -Flight
if errorlevel 1 pause
popd
