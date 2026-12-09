@echo off
rem Contra SX: checksum of the game files that must be the same for all online players (see check_files.txt)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\check_files.ps1"
pause
