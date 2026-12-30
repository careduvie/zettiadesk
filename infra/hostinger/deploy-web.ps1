<#
.SYNOPSIS
    Publica os arquivos estáticos do portal ZettiaDesk na hospedagem Hostinger.
.DESCRIPTION
    Carrega automaticamente as credenciais SSH do arquivo .env na raiz do repositório
    (caso não informadas via parâmetros) e verifica se domains/<dominio>/public_html existe.
#>
param(
    [string]$SshHost = "",
    [int]$SshPort = 0,
    [string]$SshUser = "",
    [string]$Domain = ""
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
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

if (-not $SshHost) { $SshHost = $env:HOSTINGER_SSH_HOST }
if ($SshPort -le 0 -and $env:HOSTINGER_SSH_PORT) { $SshPort = [int]$env:HOSTINGER_SSH_PORT }
if ($SshPort -le 0) { $SshPort = 22 }
if (-not $SshUser) { $SshUser = $env:HOSTINGER_SSH_USER }
if (-not $Domain) { $Domain = $env:HOSTINGER_DOMAIN }
if (-not $Domain) { $Domain = "desk.zettia.com.br" }

if (-not $SshHost -or -not $SshUser) {
    throw "Defina HOSTINGER_SSH_HOST e HOSTINGER_SSH_USER no arquivo .env local ou via parâmetros."
}

$WebDir = Join-Path $RepoRoot "web"
if (-not (Test-Path (Join-Path $WebDir "index.html"))) {
    throw "Arquivo web\index.html não encontrado em: $WebDir"
}

$RemoteTarget = "${SshUser}@${SshHost}"
$CheckCmd = "test -d domains/$Domain/public_html && echo EXISTS || echo STAGING"
$Mode = (ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -p $SshPort $RemoteTarget $CheckCmd).Trim()

if ($Mode -eq "EXISTS") {
    $DestDir = "domains/$Domain/public_html"
    Write-Host "[Deploy] Subdomínio encontrado. Publicando em ~/$DestDir ..." -ForegroundColor Green
} else {
    $DestDir = "zettiadesk-web-staging"
    Write-Host "[Staging] Diretório domains/$Domain/public_html ainda não existe (criar no hPanel primeiro)." -ForegroundColor Yellow
    Write-Host "[Staging] Enviando arquivos para ~/$DestDir ..." -ForegroundColor Yellow
}

ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -p $SshPort $RemoteTarget "mkdir -p $DestDir/assets $DestDir/downloads"

scp -P $SshPort -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no `
    "$WebDir\index.html" `
    "$WebDir\404.html" `
    "$WebDir\termos.html" `
    "$WebDir\privacidade.html" `
    "$WebDir\style.css" `
    "$WebDir\theme.js" `
    "$WebDir\.htaccess" `
    "$WebDir\robots.txt" `
    "$WebDir\sitemap.xml" `
    "$WebDir\LICENSE-AGPL-3.0.txt" `
    "${RemoteTarget}:${DestDir}/"

scp -P $SshPort -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no `
    "$WebDir\assets\logo.png" `
    "${RemoteTarget}:${DestDir}/assets/"

$AllowedDownloads = @("zettiadesk.exe", "zettiadesk.deb", "zettiadesk.apk", "ZettiaDesk-Source-AGPLv3.tar.gz", "SHA256SUMS.txt", "version.json")
$Binaries = Get-ChildItem -Path (Join-Path $WebDir "downloads") -File | Where-Object { $AllowedDownloads -contains $_.Name }
foreach ($Bin in $Binaries) {
    Write-Host "[Upload] Enviando binário $($Bin.Name)..." -ForegroundColor Cyan
    scp -P $SshPort -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no $Bin.FullName "${RemoteTarget}:${DestDir}/downloads/"
    if ($LASTEXITCODE -ne 0) { throw "Falha ao enviar $($Bin.Name)." }
}

Write-Host "[Concluído] Arquivos sincronizados em ~/$DestDir no servidor Hostinger." -ForegroundColor Green
