@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM Wi-Fi LAN IP (გამოვრიცხავთ hotspot 192.168.137.x)
set "LAN_IP="
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -like '192.168.*' -and $_.IPAddress -notlike '192.168.137.*' } | Select-Object -ExpandProperty IPAddress -First 1"`) do set "LAN_IP=%%i"

echo.
echo === Inventory Manager — ქსელის რეჟიმი ===
if defined LAN_IP (
  echo სხვა კომპიუტერიდან გახსენი:
  echo   http://%LAN_IP%:8501
) else (
  echo IP ვერ მოიძებნა — გაუშვი: ipconfig
)
echo.
echo პირველად თუ არ იხსნება ქსელიდან, Admin-ად გაუშვი:
echo   scripts\open_firewall_8501.ps1
echo გასაჩერებლად: Ctrl+C
echo.

if exist "venv\Scripts\activate.bat" (
  call venv\Scripts\activate.bat
) else if exist ".venv\Scripts\activate.bat" (
  call .venv\Scripts\activate.bat
)

streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
pause
