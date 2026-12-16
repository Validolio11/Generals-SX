@echo off
rem Creates the desktop shortcut "Generals SX" to the SX launcher (not the old Contra launcher).
powershell -NoProfile -Command "$g=(Resolve-Path '%~dp0..').Path; $l=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Generals SX.lnk'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($l); $s.TargetPath=Join-Path $g 'Contra_S\Launcher\Generals SX.exe'; $s.WorkingDirectory=Join-Path $g 'Contra_S\Launcher'; $s.IconLocation=(Join-Path $g 'Contra_S\Launcher\Generals SX.exe')+',0'; $s.Save(); Write-Host ('Shortcut: '+$l)"
pause
