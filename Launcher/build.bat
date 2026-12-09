@echo off
rem Builds "Generals SX.exe" (the launcher; icon from make_icon.ps1) next to this file. The launcher must be closed.
cd /d "%~dp0"
"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe" -nologo -codepage:65001 -target:winexe -optimize -platform:anycpu -win32manifest:app.manifest -win32icon:GeneralsSX.ico -resource:GeneralsSX_256.png,GeneralsSX_256.png -r:System.Windows.Forms.dll -r:System.Drawing.dll -r:System.Core.dll -r:System.Web.Extensions.dll -r:System.IO.Compression.dll -r:System.IO.Compression.FileSystem.dll "-out:Generals SX.exe" ContraSXLauncher.cs
