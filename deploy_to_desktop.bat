@echo off
setlocal EnableExtensions
set "SOURCE=%~dp0"
set "DESKTOP=%USERPROFILE%\Desktop"
if not exist "%DESKTOP%" if exist "%USERPROFILE%\OneDrive\Desktop" set "DESKTOP=%USERPROFILE%\OneDrive\Desktop"
set "TARGET=%DESKTOP%\Mobin Azimi Pour"

if not exist "%TARGET%" mkdir "%TARGET%"

set "LAUNCHER="
for %%F in ("%SOURCE%jarvisv12.exe" "%SOURCE%Delphi\Win32\Debug\jarvisv12.exe" "%SOURCE%Delphi\Win32\Release\jarvisv12.exe" "%SOURCE%Delphi\Win64\Debug\jarvisv12.exe" "%SOURCE%Delphi\Win64\Release\jarvisv12.exe") do (
  if exist "%%~F" set "LAUNCHER=%%~F"
)
if not defined LAUNCHER (
  echo ERROR: jarvisv12.exe not found. Build the Delphi project first.
  pause
  exit /b 1
)

set "CORE="
for %%F in ("%SOURCE%jarvis-core.exe" "%SOURCE%dist\jarvis-core.exe" "%SOURCE%core\jarvis-core.exe") do (
  if exist "%%~F" set "CORE=%%~F"
)
if not defined CORE (
  echo ERROR: jarvis-core.exe not found. Download the GitHub Actions artifact and extract it here.
  pause
  exit /b 1
)

copy /Y "%LAUNCHER%" "%TARGET%\jarvisv12.exe" >nul || exit /b 1
copy /Y "%CORE%" "%TARGET%\jarvis-core.exe" >nul || exit /b 1

echo.
echo JARVIS files copied to:
echo %TARGET%
echo.
pause
