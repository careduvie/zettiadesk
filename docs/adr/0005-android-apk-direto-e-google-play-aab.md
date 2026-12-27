# 0005 — Android: Build Duplo (`zettiadesk.apk` Direto e `zettiadesk-play.aab` Google Play)

- **Status:** Aceita
- **Data:** 2026-12-26

## Contexto
Para estender o ZettiaDesk ao **Android (`arm64-v8a`)** com suporte a distribuição direta em `desk.zettia.com.br` e publicação futura na **Google Play Store** (que elimina o bloqueio de *"Configurações restritas"* do Android 13+), é necessário respeitarsimultaneamente:
1. As regras de **Pagamentos da Google Play** (apps comerciais não podem pedir doação PIX nem checkout externo fora do Play Billing).
2. As exigências de **`AccessibilityService`** (Divulgação Proeminente dentro do app antes de abrir Configurações do sistema).
3. As restrições técnicas de **JNI do RustDesk `1.5.5`** (`namespace` Kotlin/JNI precisa permanecer `com.carriez.flutter_hbb` mesmo ao trocar o `applicationId`).

## Decisão
1. **Identidade Android própria:** `applicationId "br.com.zettia.zettiadesk"` no `defaultConfig` de `build.gradle`, mantendo `namespace "com.carriez.flutter_hbb"` intacto para não quebrar bindings nativos (`Java_ffi_FFI_*`). Labels (`ZettiaDesk`, `ZettiaDesk Controle Remoto`), deep link (`zettiadesk://`) e ícones adaptativos gerados a partir do `.ico` oficial.
2. **Dois sabores (*flavors*) a partir do mesmo core Rust compilado uma única vez:**
   - **`direct` (`zettiadesk.apk`):** `kZettiaPlayStoreFlavor = false` — licença por CNPJ, Minhas Faturas PIX e apoio comunitário PIX habilitados.
   - **`play` (`zettiadesk-play.aab`):** `kZettiaPlayStoreFlavor = true` — oculta botões/modais de doação e pagamento PIX externo, mantendo ativação corporativa por CNPJ + Código (Enterprise/Companion App).
3. **Prominent Disclosure obrigatória:** `showZettiaAccessibilityDisclosure(context)` é exibido antes de `serverModel.toggleInput()` em `flutter/lib/mobile/pages/server_page.dart`.
4. **Assinatura segura via Secrets:** o job `build-android-arm64` lê `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEY_ALIAS`, `ANDROID_STORE_PASSWORD` e `ANDROID_KEY_PASSWORD`. Na ausência deles, gera keystore temporária com aviso claro (somente para testes locais, jamais para publicar na Google Play).
5. **UI mobile simplificada:** oculta configuração manual de servidor (`_hideServer = true`), substitui links para `desk.zettia.com.br` e adiciona diálogo **Sobre o ZettiaDesk** com GNU AGPL-3.0, LGPD e botão de licença.

## Consequências
- **Positivas:** conformidade pronta para submissão na Google Play Store, tempo mínimo de CI (core Rust compilado 1 vez para os dois artefatos) e experiência limpa para suporte assistido em celulares.
- **Negativas / Riscos:** no Android comum (sem MDM/Device Owner), telas protegidas (`FLAG_SECURE`, ex.: bancos) continuam pretas por segurança nativa do sistema operacional.
