# Cloudflare Tunnel setup for admin.geekspot.ge
# Run once:
#   powershell -ExecutionPolicy Bypass -File scripts\setup_cloudflare_tunnel.ps1

$ErrorActionPreference = "Stop"
$Cloudflared = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
$TunnelName = "inventory-admin"
$Hostname = "admin.geekspot.ge"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$CfDir = Join-Path $env:USERPROFILE ".cloudflared"
$ProjectCfDir = Join-Path $ProjectRoot "cloudflare"
$ConfigPath = Join-Path $ProjectCfDir "config.yml"

if (-not (Test-Path $Cloudflared)) {
    throw "cloudflared not found: $Cloudflared"
}

New-Item -ItemType Directory -Force -Path $ProjectCfDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $ProjectCfDir "credentials") | Out-Null

Write-Host ""
Write-Host "=== 1/4 Cloudflare Login ===" -ForegroundColor Cyan
Write-Host "Browser will open. Login to Cloudflare and authorize zone: geekspot.ge"
Write-Host ""

$certPath = Join-Path $CfDir "cert.pem"
if (-not (Test-Path $certPath)) {
    & $Cloudflared tunnel login
    if ($LASTEXITCODE -ne 0) { throw "Login failed" }
} else {
    Write-Host "cert.pem already exists - skipping login."
}

Write-Host ""
Write-Host "=== 2/4 Create tunnel ($TunnelName) ===" -ForegroundColor Cyan
$listText = & $Cloudflared tunnel list 2>$null | Out-String
if ($listText -match [regex]::Escape($TunnelName)) {
    Write-Host "Tunnel already exists: $TunnelName"
} else {
    & $Cloudflared tunnel create $TunnelName
    if ($LASTEXITCODE -ne 0) { throw "Tunnel create failed" }
}

$tunnelId = $null
$listJson = & $Cloudflared tunnel list --output json 2>$null
if ($listJson) {
    try {
        $tunnels = $listJson | ConvertFrom-Json
        $match = @($tunnels | Where-Object { $_.name -eq $TunnelName }) | Select-Object -First 1
        if ($match) { $tunnelId = $match.id }
    } catch {
        Write-Host "Could not parse tunnel list JSON, trying fallback..."
    }
}

if (-not $tunnelId) {
    $uuidFile = Get-ChildItem $CfDir -Filter "*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($uuidFile) {
        $tunnelId = [System.IO.Path]::GetFileNameWithoutExtension($uuidFile.Name)
    }
}

if (-not $tunnelId) { throw "Tunnel UUID not found" }

$credSource = Join-Path $CfDir "$tunnelId.json"
$credDest = Join-Path $ProjectCfDir "credentials\$tunnelId.json"
if (-not (Test-Path $credSource)) {
    throw "Credentials file not found: $credSource"
}
Copy-Item $credSource $credDest -Force
Write-Host "Tunnel ID: $tunnelId"

Write-Host ""
Write-Host "=== 3/4 DNS route: $Hostname ===" -ForegroundColor Cyan
& $Cloudflared tunnel route dns $TunnelName $Hostname
Write-Host "(If DNS already exists, that is OK)"

Write-Host ""
Write-Host "=== 4/4 Write config.yml ===" -ForegroundColor Cyan
$credPathYaml = ($credDest -replace "\\", "/")
$yaml = @(
    "tunnel: $tunnelId"
    "credentials-file: $credPathYaml"
    ""
    "ingress:"
    "  - hostname: $Hostname"
    "    service: http://127.0.0.1:8501"
    "  - service: http_status:404"
) -join "`n"
[System.IO.File]::WriteAllText($ConfigPath, $yaml + "`n")

Write-Host "Created: $ConfigPath"
Write-Host ""
Write-Host "DONE. Next:" -ForegroundColor Green
Write-Host "  1) start_lan.bat"
Write-Host "  2) start_tunnel.bat"
Write-Host "  3) open https://$Hostname"
Write-Host "Or both: start_admin_site.bat"
Write-Host ""
