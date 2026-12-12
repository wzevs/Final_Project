@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo === Inventory + Tunnel (admin.geekspot.ge) ===
echo იხსნება ორი ფანჯარა: Streamlit + Cloudflare Tunnel
echo ლინკი: https://admin.geekspot.ge
echo.
echo გააშვი ეს ფაილი Explorer-დან ან CMD-დან (არა PowerShell paste).
echo.

start "Streamlit LAN" "%~dp0start_lan.bat"
timeout /t 5 /nobreak >nul
start "Cloudflare Tunnel" "%~dp0start_tunnel.bat"
