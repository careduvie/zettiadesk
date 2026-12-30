<#
.SYNOPSIS
    Espelha os binários e o código-fonte da última GitHub Release para o portal web na Hostinger.
.DESCRIPTION
    Baixa os artefatos da última release pública de careduvie/zettiadesk para web\downloads\,
    remove artefatos legados locais/remotos e executa deploy-web.ps1 (que lê as credenciais SSH do .env).
#>
param(
    [string]$Repo = "careduvie/zettiadesk",
    [string]$Tag = "latest"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$DownloadsDir = Join-Path $RepoRoot "web\downloads"
$DeployScript = Join-Path $PSScriptRoot "deploy-web.ps1"
$ObsoleteAssets = @("ZettiaDesk-Portable-x64.exe", "ZettiaDesk-x86_64.AppImage", "ZettiaDesk-x86_64.deb")
$PublicAssets = @("zettiadesk.exe", "zettiadesk.deb", "zettiadesk.apk", "ZettiaDesk-Source-AGPLv3.tar.gz", "SHA256SUMS.txt", "version.json")
$ExcludedLocalAssets = @("zettiadesk-play.aab")

New-Item -ItemType Directory -Force -Path $DownloadsDir | Out-Null

foreach ($Old in ($ObsoleteAssets + $ExcludedLocalAssets)) {
    $OldPath = Join-Path $DownloadsDir $Old
    if (Test-Path $OldPath) {
        Remove-Item -Force $OldPath
    }
}

Write-Host "[Sync] Baixando artefatos públicos da release '$Tag' de $Repo..." -ForegroundColor Cyan
$DownloadArgs = @("release", "download")
if ($Tag -ne "latest") {
    $DownloadArgs += $Tag
}
$DownloadArgs += @("-R", $Repo, "--dir", $DownloadsDir, "--clobber")
foreach ($Asset in $PublicAssets) {
    $DownloadArgs += @("--pattern", $Asset)
}
& gh @DownloadArgs

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao baixar artefatos públicos da release no GitHub."
}

foreach ($Asset in $PublicAssets) {
    $AssetPath = Join-Path $DownloadsDir $Asset
    if (-not (Test-Path $AssetPath)) {
        throw "Artefato público esperado não encontrado após download: $AssetPath"
    }
}

$EnvFile = Join-Path $RepoRoot ".env"
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line.Split("=", 2)
            $key = $parts[0].Trim()
            $val = $parts[1].Trim()
            if (-not [Environment]::GetEnvironmentVariable($key)) {
                [Environment]::SetEnvironmentVariable($key, $val)
            }
        }
    }
}

if ($env:HOSTINGER_SSH_HOST -and $env:HOSTINGER_SSH_USER) {
    $Port = if ($env:HOSTINGER_SSH_PORT) { [int]$env:HOSTINGER_SSH_PORT } else { 22 }
    $Domain = if ($env:HOSTINGER_DOMAIN) { $env:HOSTINGER_DOMAIN } else { "desk.zettia.com.br" }
    $RmArgs = ($ObsoleteAssets | ForEach-Object { "domains/$Domain/public_html/downloads/$_" }) -join " "
    ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -p $Port "$($env:HOSTINGER_SSH_USER)@$($env:HOSTINGER_SSH_HOST)" "rm -f $RmArgs"
}

Write-Host "[Deploy] Enviando artefatos atualizados para a Hostinger..." -ForegroundColor Green
powershell -NoProfile -ExecutionPolicy Bypass -File $DeployScript
if ($LASTEXITCODE -ne 0) {
    throw "Falha ao executar deploy-web.ps1."
}
