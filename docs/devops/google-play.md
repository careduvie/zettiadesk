# Runbook de Publicação Android & Google Play — ZettiaDesk

## 1. Gerar sua Keystore Fixa de Produção (executar 1 única vez)
> **CRÍTICO:** Guarde o arquivo `.jks` e as senhas em local seguro offline (backup duplo). Se perder a Keystore, não será possível atualizar o app instalado. **Jamais comite `.jks` no Git.**

```bash
keytool -genkeypair -v \
  -keystore zettiadesk-release.jks \
  -alias zettiadesk \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=ZettiaDesk, O=Zettia, L=Campinas, ST=SP, C=BR"
```

Converter para Base64 (no PowerShell Windows):
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("zettiadesk-release.jks")) | Set-Clipboard
```

## 2. Cadastrar os 4 Secrets no GitHub Actions
Em **Settings → Secrets and variables → Actions** de `careduvie/zettiadesk`:
- `ANDROID_KEYSTORE_BASE64`: texto Base64 gerado acima.
- `ANDROID_KEY_ALIAS`: `zettiadesk`
- `ANDROID_STORE_PASSWORD`: senha da keystore.
- `ANDROID_KEY_PASSWORD`: senha da chave.

## 3. Enviar o `zettiadesk-play.aab` no Google Play Console
1. **Tipo de conta recomendado:** **Organização** (CNPJ + D-U-N-S gratuito; evita a regra de 12 testadores por 14 dias de contas pessoais novas). Taxa única: US\$ 25.
2. **Nome do pacote:** `br.com.zettia.zettiadesk`.
3. **Política de Privacidade:** `https://desk.zettia.com.br/privacidade.html`.
4. **Data Safety (Segurança de Dados):** informar que não coleta nem compartilha conteúdo de tela, áudio, arquivos ou senhas (criptografia E2E ponta a ponta).
5. **Ativar Play App Signing** ao enviar `zettiadesk-play.aab`.

## 4. Declaração de `AccessibilityService` (texto pronto PT-BR)
> "O ZettiaDesk é um aplicativo de acesso remoto para suporte técnico assistido. A permissão `AccessibilityService` é utilizada exclusivamente para permitir que o técnico autorizado execute toques, gestos e digitação na tela do usuário durante uma sessão de suporte iniciada voluntariamente por ele. O usuário vê uma tela de divulgação proeminente antes de habilitar a permissão, o controle só funciona enquanto o compartilhamento está ativo, nenhum dado de tela é coletado ou armazenado em servidores da Zettia e a permissão pode ser revogada a qualquer momento."

## 5. Roteiro do Vídeo de Demonstração (~1 min, YouTube não listado)
1. Abrir o ZettiaDesk no celular (0:00–0:10).
2. Tocar em **Compartilhar tela** e depois em **Controle de entrada**, mostrando a tela de **Divulgação Proeminente** (`Permissão de Controle Remoto`) (0:10–0:25).
3. Tocar em **Entendi, continuar**, ativar **ZettiaDesk Controle Remoto** em Acessibilidade (0:25–0:40).
4. Mostrar o técnico no PC movendo/tocando na tela do celular e encerrar a sessão (0:40–1:00).
