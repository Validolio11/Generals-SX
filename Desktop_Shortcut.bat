@echo off
rem Creates the desktop shortcut "Contra SX" to Contra_Launcher.exe (in the game folder, one level above this file).
powershell -NoProfile -Command "$g=(Resolve-Path '%~dp0..').Path; $l=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Contra SX.lnk'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($l); $s.TargetPath=Join-Path $g 'Contra_Launcher.exe'; $s.WorkingDirectory=$g; $s.IconLocation=(Join-Path $g 'Contra_Launcher.exe')+',0'; $s.Save(); Write-Host ('Shortcut: '+$l)"
pause
