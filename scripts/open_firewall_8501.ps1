# საჭიროებს Administrator PowerShell-ს
# გაშვება: მარჯვენა ღილაკი → Run with PowerShell (Admin)
# ან: start_lan.bat გაშვებამდე ერთხელ

$ruleName = "Streamlit Inventory 8501"
$existing = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Firewall წესი უკვე არსებობს: $ruleName"
} else {
    New-NetFirewallRule `
        -DisplayName $ruleName `
        -Direction Inbound `
        -Action Allow `
        -Protocol TCP `
        -LocalPort 8501 `
        -Profile Any | Out-Null
    Write-Host "შეიქმნა firewall წესი: $ruleName (TCP 8501)"
}

Write-Host ""
Write-Host "LAN მისამართები:"
Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -like "192.168.*" -and $_.IPAddress -notlike "192.168.137.*" } |
    ForEach-Object { Write-Host ("  http://{0}:8501  ({1})" -f $_.IPAddress, $_.InterfaceAlias) }

Write-Host ""
Write-Host "დააჭირე Enter-ს..."
Read-Host | Out-Null
