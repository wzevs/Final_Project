@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "CF=C:\Program Files (x86)\cloudflared\cloudflared.exe"
set "CFG=%~dp0cloudflare\config.yml"

if not exist "%CFG%" (
  echo ჯერ გაუშვი setup:
  echo   powershell -ExecutionPolicy Bypass -File scripts\setup_cloudflare_tunnel.ps1
  pause
  exit /b 1
)

echo.
echo === Cloudflare Tunnel — admin.geekspot.ge ===
echo Streamlit უნდა იყოს გაშვებული პორტზე 8501
echo გასაჩერებლად: Ctrl+C
echo.

"%CF%" tunnel --config "%CFG%" run
pause
