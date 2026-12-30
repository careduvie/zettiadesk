<#
.SYNOPSIS
    Gera a Keystore fixa de produção do ZettiaDesk (Android / Google Play) e cadastra os 4 secrets no GitHub Actions.
.DESCRIPTION
    Armazena o arquivo zettiadesk-release.jks fora do repositório Git (padrão: %USERPROFILE%\ZettiaDesk-Cofre)
    e envia as credenciais diretamente via stdin para `gh secret set`, sem exibir senhas no console.
#>
param(
    [string]$CofreDir = (Join-Path $env:USERPROFILE "ZettiaDesk-Cofre"),
    [string]$Repo = "careduvie/zettiadesk",
    [string]$Alias = "zettiadesk"
)

$ErrorActionPreference = "Stop"

function Convert-SecureStringToPlainText {
    param([Parameter(Mandatory = $true)][System.Security.SecureString]$SecureValue)
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureValue)
    try {
        return [System.Runtime.InteropServices.Marshal]::PtrToStringUni($bstr)
    } finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

$KeytoolCmd = Get-Command keytool -ErrorAction SilentlyContinue
if (-not $KeytoolCmd) {
    throw "Comando 'keytool' não encontrado no PATH. Instale ou adicione o JDK (bin/) ao PATH."
}

$GhCmd = Get-Command gh -ErrorAction SilentlyContinue
if (-not $GhCmd) {
    throw "GitHub CLI ('gh') não encontrado no PATH."
}

& gh auth status 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Sessão do GitHub CLI não autenticada. Execute 'gh auth login' antes de continuar."
}

New-Item -ItemType Directory -Force -Path $CofreDir | Out-Null
$KeystorePath = Join-Path $CofreDir "zettiadesk-release.jks"

# Trava de segurança: jamais sobrescrever uma keystore de produção existente.
if (Test-Path -LiteralPath $KeystorePath) {
    throw "Já existe uma keystore em '$KeystorePath'. Operação abortada para proteger a chave de produção."
}

Write-Host "=== Geração da Keystore Fixa ZettiaDesk (Google Play) ===" -ForegroundColor Cyan
Write-Host "Destino seguro (fora do Git): $KeystorePath"
Write-Host "Repositório GitHub Secrets  : $Repo"
Write-Host "Alias                       : $Alias"
Write-Host ""

$SecurePass1 = Read-Host "Digite uma senha forte para a keystore (mínimo 12 caracteres)" -AsSecureString
$SecurePass2 = Read-Host "Confirme a senha da keystore" -AsSecureString

$Pass1 = Convert-SecureStringToPlainText -SecureValue $SecurePass1
$Pass2 = Convert-SecureStringToPlainText -SecureValue $SecurePass2

try {
    if ($Pass1.Length -lt 12) {
        throw "A senha precisa ter pelo menos 12 caracteres."
    }
    if ($Pass1 -cne $Pass2) {
        throw "As senhas informadas não conferem."
    }

    Write-Host "`n[1/3] Gerando $KeystorePath (RSA 2048, validade 10.000 dias)..." -ForegroundColor Green
    $env:ZD_STORE_PASS = $Pass1
    try {
        & $KeytoolCmd.Source -genkeypair -v `
            -keystore $KeystorePath `
            -alias $Alias `
            -storepass:env ZD_STORE_PASS `
            -keypass:env ZD_STORE_PASS `
            -keyalg RSA -keysize 2048 -validity 10000 `
            -dname "CN=ZettiaDesk, O=Zettia, L=Campinas, ST=SP, C=BR"
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao executar keytool (código $LASTEXITCODE)."
        }
    } finally {
        Remove-Item Env:ZD_STORE_PASS -ErrorAction SilentlyContinue
    }

    Write-Host "[2/3] Enviando os 4 secrets para $Repo (via stdin, sem exibir valores)..." -ForegroundColor Green
    $KeystoreBytes = [System.IO.File]::ReadAllBytes($KeystorePath)
    $KeystoreB64 = [Convert]::ToBase64String($KeystoreBytes)

    $KeystoreB64 | & gh secret set ANDROID_KEYSTORE_BASE64 -R $Repo
    if ($LASTEXITCODE -ne 0) { throw "Falha ao gravar secret ANDROID_KEYSTORE_BASE64." }

    $Alias | & gh secret set ANDROID_KEY_ALIAS -R $Repo
    if ($LASTEXITCODE -ne 0) { throw "Falha ao gravar secret ANDROID_KEY_ALIAS." }

    $Pass1 | & gh secret set ANDROID_STORE_PASSWORD -R $Repo
    if ($LASTEXITCODE -ne 0) { throw "Falha ao gravar secret ANDROID_STORE_PASSWORD." }

    $Pass1 | & gh secret set ANDROID_KEY_PASSWORD -R $Repo
    if ($LASTEXITCODE -ne 0) { throw "Falha ao gravar secret ANDROID_KEY_PASSWORD." }

    Write-Host "[3/3] Conferindo secrets cadastrados no repositório:" -ForegroundColor Green
    & gh secret list -R $Repo

    Write-Host "`n[AÇÃO OBRIGATÓRIA — BACKUP DUPLO OFFLINE]" -ForegroundColor Yellow
    Write-Host "1. Faça backup duplo offline (pendrive/cofre criptografado) de:"
    Write-Host "   - Arquivo: $KeystorePath"
    Write-Host "   - Alias  : $Alias"
    Write-Host "   - Senha  : (guarde no seu gerenciador de senhas)"
    Write-Host "   Se perder esta keystore ou senha, não será possível assinar atualizações futuras na Google Play."
    Write-Host "2. Nunca copie ou commite o arquivo .jks dentro do repositório Git."
    Write-Host "3. Dispare um novo build assinado antes de subir o zettiadesk-play.aab:"
    Write-Host "   gh workflow run build-zettiadesk.yml -f rustdesk_tag=1.5.5"
} finally {
    $Pass1 = $null
    $Pass2 = $null
    $KeystoreB64 = $null
    $KeystoreBytes = $null
}
