# Visão do Produto — ZettiaDesk

## Propósito
Oferecer uma ferramenta própria de acesso remoto rápido, leve e segura dentro do ecossistema **Zettia** (`https://desk.zettia.com.br`), eliminando configurações técnicas para o cliente final e mantendo o tráfego de tela e controle 100% direto entre os computadores envolvidos (Peer-to-Peer).

## Proposta de Valor
- **Zero Configuração:** O usuário baixa o executável portátil, abre e já enxerga seu **ID** e **Senha Temporária**.
- **Ponte P2P Pura:** O servidor de sinalização (`<HOST_SINALIZACAO_HBBS>`) atua exclusivamente na descoberta de pares e *NAT Hole Punching*, consumindo banda mínima sem rotear vídeo pelo servidor.
- **Privacidade & Criptografia E2E:** Sessões protegidas por criptografia nativa ponta a ponta (`Curve25519` / `XSalsa20-Poly305` / `NaCl`) sem acesso do servidor ao conteúdo da tela.
- **Código Aberto & Evolução Própria:** Baseado inicialmente no RustDesk (`1.5.5`) sob GNU AGPL-3.0, evoluído segundo os padrões de engenharia da Zettia (`AGENTS.md`).

## Fatiamento de Fases
| Fase | Escopo | Plataformas |
| :--- | :--- | :--- |
| **Fase 1 (MVP Atual)** | Portal `desk.zettia.com.br`, `hbbs` em Podman rootless, cliente Desktop UI minimalista e CI em nuvem | **Windows (`.exe` portátil)** e **Linux (`.deb`)** |
| **Fase 2 (Expansão)** | Adaptação da UI Mobile (`flutter/lib/mobile/`), assinatura Apple Developer e serviços comerciais isolados via API | **Android (`.apk`)** e **macOS (`.dmg`)** |
