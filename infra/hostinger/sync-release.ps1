<#
.SYNOPSIS
    Espelha os binários e o código-fonte da última GitHub Release para o portal web na Hostinger.
.DESCRIPTION
    Baixa os artefatos da última release pública de careduvie/zettiadesk para web\downloads\
    e executa deploy-web.ps1 (que lê as credenciais SSH do arquivo .env local).
#>
param(
    [string]$Repo = "careduvie/zettiadesk",
    [string]$Tag = "latest"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$DownloadsDir = Join-Path $RepoRoot "web\downloads"
$DeployScript = Join-Path $PSScriptRoot "deploy-web.ps1"

New-Item -ItemType Directory -Force -Path $DownloadsDir | Out-Null

Write-Host "[Sync] Baixando artefatos da release '$Tag' de $Repo..." -ForegroundColor Cyan
if ($Tag -eq "latest") {
    gh release download -R $Repo --dir $DownloadsDir --clobber
} else {
    gh release download $Tag -R $Repo --dir $DownloadsDir --clobber
}

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao baixar artefatos da release no GitHub."
}

Write-Host "[Deploy] Enviando artefatos atualizados para a Hostinger..." -ForegroundColor Green
& $DeployScript
