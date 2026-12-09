@echo off
chcp 65001 >nul
title Contra SX — Звіт замірів після гри
cd /d "%~dp0.."
python "%~dp0Tools\profile_report.py"
echo.
echo Звіт також збережено у Contra_S\Profiler\latest_report.txt
pause
