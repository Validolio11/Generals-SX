@echo off
rem Draws Launcher\CameraPreview.jpg (real Contra units for the camera height gauge of the launcher) from the game archives.
cd /d "%~dp0"
"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe" -nologo -codepage:65001 -optimize -r:System.Drawing.dll -r:System.Core.dll "-out:%TEMP%\csx_camera_preview.exe" build_camera_preview.cs || exit /b 1
"%TEMP%\csx_camera_preview.exe" "%~dp0..\.." "%~dp0..\Launcher\CameraPreview.jpg" %*
