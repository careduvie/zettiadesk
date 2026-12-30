# Runbook de Publicação Android & Google Play Console — ZettiaDesk

> [!WARNING]
> **NÃO envie o `zettiadesk-play.aab` do build `#29` para o Google Play Console.**
> Ele foi compilado antes do cadastro dos secrets `ANDROID_KEYSTORE_*` (usa keystore temporária de 365 dias).
> Execute o **Passo 1** abaixo e gere um novo build assinado antes do primeiro envio.

## 0. Pré-requisitos técnicos já prontos no projeto
- **Application ID:** `br.com.zettia.zettiadesk` (`namespace` JNI interno preservado).
- **Target SDK / Compile SDK:** `36` (Android 16) · **Arquitetura:** `arm64-v8a`.
- **Flavor Google Play (`--play-store-flavor`):** oculta botões de doação/checkout PIX externo e mantém apenas ativação corporativa.
- **Permissões limpas:** `MANAGE_EXTERNAL_STORAGE`, `READ_EXTERNAL_STORAGE`, `WRITE_EXTERNAL_STORAGE` removidas via `tools:node="remove"`, sem `REQUEST_INSTALL_PACKAGES`.
- **Versionamento automático:** `--build-name` (`1.5.5`) e `--build-number` (`github.run_number`) injetados no APK e no AAB no CI para garantir `versionCode` sempre crescente.

## 1. Gerar Keystore Fixa e Assinar o AAB Definitivo (executar 1 única vez)
Execute no PowerShell na raiz do repositório (a senha será pedida de forma oculta e nunca exibida no terminal):

```powershell
powershell -ExecutionPolicy Bypass -File infra\android\gerar-keystore-play.ps1
```

O script cria `%USERPROFILE%\ZettiaDesk-Cofre\zettiadesk-release.jks` (fora do Git) e cadastra automaticamente os 4 secrets em `careduvie/zettiadesk`:
- `ANDROID_KEYSTORE_BASE64`
- `ANDROID_KEY_ALIAS` (`zettiadesk`)
- `ANDROID_STORE_PASSWORD`
- `ANDROID_KEY_PASSWORD`

Em seguida:
1. **Faça backup duplo offline** do arquivo `zettiadesk-release.jks` e da senha (cofre de senhas + pendrive/mídia offline). Sem ela não há como atualizar o app na loja.
2. **Dispare o build definitivo assinado** e baixe o artefato `ZettiaDesk-Android-arm64` → `zettiadesk-play.aab`:
   ```powershell
   gh workflow run build-zettiadesk.yml -f rustdesk_tag=1.5.5
   ```

## 2. Ficha da Loja (Textos Prontos — Português do Brasil)
- **Tipo de conta recomendado:** Organização (CNPJ + D-U-N-S gratuito; evita a trava de 12 testadores por 14 dias de contas pessoais novas). Taxa única: US$ 25.
- **Nome do pacote:** `br.com.zettia.zettiadesk`
- **Nome do app:** `ZettiaDesk`
- **Descrição curta (≤ 80 caracteres):**
  `Acesso remoto P2P direto e criptografado para suporte técnico sem configuração.` *(79 caracteres)*
- **Descrição completa:**
  > O ZettiaDesk é uma solução de acesso remoto direto Peer-to-Peer (P2P) com criptografia ponta a ponta (Curve25519 / NaCl), criada para suporte técnico rápido, simples e seguro entre Android, Windows e Linux.
  >
  > **Destaques:**
  > - 1 conexão ativa gratuita sempre liberada.
  > - Conexão direta P2P de baixa latência com fallback automático criptografado em redes com firewall corporativo.
  > - Criptografia ponta a ponta (E2E): tela, áudio, mouse, teclado e toques não são armazenados em servidores intermediários.
  > - Controle remoto por toque via Serviço de Acessibilidade mediante autorização explícita e tela de divulgação proeminente.
  > - Interface leve, moderna e com suporte a Tema Claro e Tema Escuro.
  >
  > **Observação de privacidade:** nenhuma gravação é enviada aos servidores Zettia. A permissão de controle pode ser revogada a qualquer momento nas configurações do Android.
  >
  > **Código aberto (GNU AGPL-3.0):** derivado do projeto aberto RustDesk (sem afiliação oficial com a marca RustDesk). Código-fonte disponível em `https://github.com/careduvie/zettiadesk`.
- **Categoria:** `Ferramentas`
- **E-mail de contato:** `zettia@zettia.com.br`
- **Site oficial:** `https://desk.zettia.com.br`
- **Política de Privacidade:** `https://desk.zettia.com.br/privacidade.html`

## 3. Artes e Capturas de Tela
- **Ícone do app (512 × 512 PNG):** [icon-512x512.png](play-store-assets/icon-512x512.png)
- **Gráfico de destaque / Feature Graphic (1024 × 500 PNG):** [feature-graphic-1024x500.png](play-store-assets/feature-graphic-1024x500.png)
- **Capturas de tela (obrigatório: 2 a 4 screenshots verticais no celular, 9:16):**
  1. Tela inicial mostrando o card **ID deste aparelho (acesso pelo PC)** e campo para conectar em outro ID.
  2. Tela de **Divulgação Proeminente** (`Permissão de Controle Remoto`) antes da Acessibilidade.
  3. Sessão remota ativa controlando um PC Windows/Linux (ou tela com controle por toque ativo).
  4. Tela **Sobre** / **Licença** exibindo os créditos e o modo claro ou escuro.

## 4. Questionários e Declarações do Play Console
1. **Play App Signing:** **Ativar** ao enviar o primeiro `zettiadesk-play.aab`.
2. **Acesso ao app:** selecionar *"Todas as funcionalidades estão disponíveis sem restrições de acesso"* (1 conexão ativa gratuita não exige login).
3. **Segurança de dados (Data Safety):**
   - Conteúdo de tela, áudio, arquivos, senhas e toques: **não coletados e não compartilhados** (tráfego criptografado E2E em trânsito).
   - ID de sessão/dispositivo e metadados técnicos básicos (apenas se o usuário ativar licença corporativa): coletados exclusivamente para funcionamento/autenticação, criptografados em trânsito (HTTPS/TLS), sem venda nem publicidade.
   - Sem SDKs de anúncios ou analytics de terceiros.
4. **Serviços em primeiro plano (Foreground Services):**
   - `mediaProjection`: compartilhamento de tela em tempo real iniciado voluntariamente pelo usuário para suporte remoto.
   - `microphone`: transmissão de áudio somente quando autorizada pelo usuário durante sessão ativa.
   - `specialUse`: mantém a disponibilidade de recebimento de suporte remoto em segundo plano com notificação fixa visível e opção de encerramento imediato.
5. **Declaração de `AccessibilityService`:**
   - **PT-BR:**
     > "O ZettiaDesk é um aplicativo de acesso remoto para suporte técnico assistido. A permissão AccessibilityService é utilizada exclusivamente para permitir que o técnico autorizado execute toques, gestos e digitação na tela do usuário durante uma sessão de suporte iniciada voluntariamente por ele. O usuário vê uma tela de divulgação proeminente antes de habilitar a permissão, o controle só funciona enquanto o compartilhamento está ativo, nenhum dado de tela é coletado ou armazenado em servidores da Zettia e a permissão pode ser revogada a qualquer momento."
   - **EN (para acelerar revisão internacional do Google):**
     > "ZettiaDesk is a remote desktop application for attended technical support. The AccessibilityService permission is used solely to allow an authorized technician to perform touch gestures and text input on the user's screen during a support session voluntarily initiated by the user. A prominent disclosure dialog is shown before enabling the permission, remote control only works while screen sharing is active, no screen data is collected or stored on Zettia servers, and the user can revoke the permission at any time."
6. **Roteiro do vídeo de demonstração (~1 min, YouTube não listado):**
   - `0:00–0:10`: abrir o ZettiaDesk no celular e tocar em **Gerar ID** / **Compartilhar tela**.
   - `0:10–0:25`: tocar em **Ativar controle** e mostrar claramente a tela de **Divulgação Proeminente**.
   - `0:25–0:40`: tocar em **Entendi, continuar** e habilitar **ZettiaDesk Controle Remoto** em Acessibilidade.
   - `0:40–1:00`: mostrar o PC controlando o celular por toque e encerrar a sessão.
