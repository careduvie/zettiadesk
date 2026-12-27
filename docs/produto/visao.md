# Visão do Produto — ZettiaDesk

## Propósito
Oferecer uma ferramenta própria de acesso remoto rápido, leve, madura e segura dentro do ecossistema **Zettia** (`https://desk.zettia.com.br`), eliminando configurações técnicas para o cliente final e mantendo o tráfego de tela e controle priorizado diretamente entre os computadores envolvidos (Peer-to-Peer) com criptografia ponta a ponta (E2E).

## Proposta de Valor
- **Zero Configuração:** O usuário baixa o executável portátil, abre e já enxerga seu **ID** e **Senha Temporária**.
- **Ponte P2P com Fallback E2E:** O servidor de sinalização (`<HOST_SINALIZACAO_HBBS>`) realiza descoberta de pares e *NAT Hole Punching*, com fallback criptografado `hbbr` (`21117/TCP`) sob CGNAT/NAT Simétrico.
- **Privacidade & Criptografia E2E:** Sessões protegidas por criptografia nativa ponta a ponta (`Curve25519` / `XSalsa20-Poly305` / `NaCl`) sem acesso do servidor ao conteúdo da tela, áudio ou senhas.
- **Modelo Comercial Justo (Open-Core + Apoio PIX):**
  - Gratuito com 1 conexão simultânea e pedido gentil de apoio PIX (**R$ 8,00** sugerido, valor editável livre) rumo à meta transparente de **R$ 3.000,00** para VPS dedicado na nuvem.
  - Planos comerciais acessíveis em Reais (**Opção B**: Plus R$ 49 / 3 canais, Profissional R$ 79 / 5 canais, Enterprise R$ 119+ / 8+ canais; anual -20%), geridos pela central multi-produto `https://licencas.zettia.com.br` com contrato de 12 meses, cancelamento grátis em 7 dias (CDC Art. 49) e conformidade LGPD.
- **Código Aberto & Evolução Própria:** Baseado inicialmente no RustDesk (`1.5.5`) sob GNU AGPL-3.0, evoluído segundo os padrões de engenharia da Zettia (`AGENTS.md`).

## Fatiamento de Fases
| Fase | Escopo | Plataformas |
| :--- | :--- | :--- |
| **Fase 1 (MVP Base)** | Portal `desk.zettia.com.br`, `hbbs` + `hbbr` em Podman rootless, cliente Desktop minimalista e CI em nuvem | **Windows (`.exe` portátil)** e **Linux (`.deb`)** |
| **Fase A (Comercial & UX/UI Atual)** | Central multi-produto (`licencas.zettia.com.br`), planos Opção B, apoio PIX R$ 8+, meta R$ 3.000, Termos/LGPD e UX Desktop (Recentes, pílula de plano, modal PIX) | **Windows / Linux + Web** |
| **Fase 2 (Expansão Mobile/Apple)** | Adaptação da UI Mobile (`flutter/lib/mobile/`), `zettiadesk.apk` (direto) + `zettiadesk-play.aab` (Google Play) com Prominent Disclosure e assinatura Apple Developer | **Android (`.apk`/`.aab`)** e **macOS (`.dmg`)** |
| **Fase 3 (Escala VPS & MDM)** | Migração para VPS dedicado pós-meta R$ 3.000, validação na borda do relay e camada corporativa MDM separada | **Infraestrutura & Corporativo** |
