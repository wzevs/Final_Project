# გაუშვი PowerShell-დან:
#   powershell -ExecutionPolicy Bypass -File .\start_admin_site.ps1

$Root = $PSScriptRoot
Write-Host ""
Write-Host "=== Inventory + Tunnel (admin.geekspot.ge) ==="
Write-Host "Link: https://admin.geekspot.ge"
Write-Host ""

Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$Root\start_lan.bat`"" -WorkingDirectory $Root
Start-Sleep -Seconds 5
Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"$Root\start_tunnel.bat`"" -WorkingDirectory $Root
