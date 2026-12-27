# Visão Geral da Arquitetura — ZettiaDesk

```mermaid
flowchart TB
    User["Usuário Final / Técnico"] -->|"1. HTTPS :443<br/>Baixa .exe / .deb / Planos / PIX"| Web["Portal Web<br/>desk.zettia.com.br"]

    subgraph CentralPrivada["Central Multi-Produto Privada (licencas.zettia.com.br — ADR 0003/0004)"]
        API["Zettia\\Central (PHP 8.2 + SQLite ESQUEMA[4])<br/>• CRUD Clientes & Sistemas/Módulos (trava histórica)<br/>• Cobranças/Faturas (lote mensal + baixa renova)<br/>• /desk/v1/* + /v1/cliente/* (autoatendimento no app)<br/>• Painel Admin 2FA TOTP / SuperAdmin horário"]
    end

    subgraph ServidorSinalizacao["Servidor de Sinalização & Fallback Linux (Podman Rootless)"]
        Router["Borda / Roteador<br/>Port Forward 21115/21116/21117 -> Host LAN"]
        PodmanHBBS["Podman Rootless (--network=host)<br/>zettiadesk-hbbs (1.1.16) -k _"]
        PodmanHBBR["Podman Rootless (--network=host)<br/>zettiadesk-hbbr (1.1.16) -k _"]
        OtherContainers["Outros Serviços no Host<br/>(100% Isolados em Volumes/Processos)"]
        Router -->|"TCP 21115<br/>TCP/UDP 21116"| PodmanHBBS
        Router -->|"TCP 21117 (fallback E2E)"| PodmanHBBR
    end

    ClientA["Cliente A (Windows .exe / Linux .deb)<br/>Endpoint, pubkey e API URL injetados no CI"] -->|"2. Registro & Hole Punching<br/>(< 5 KB)"| Router
    ClientB["Cliente B (Windows .exe / Linux .deb)<br/>Endpoint e pubkey injetados no CI"] -->|"2. Registro & Hole Punching<br/>(< 5 KB)"| Router
    ClientA <-->|"3. Tráfego Prioritário P2P Direto E2E<br/>(Vídeo, Áudio, Mouse/Teclado)<br/>Criptografia NaCl / Curve25519"| ClientB
    ClientA -.->|"3b. Fallback E2E (NAT Simétrico/CGNAT)<br/>Sem descriptografar tela/áudio"| PodmanHBBR
    ClientB -.->|"3b. Fallback E2E (NAT Simétrico/CGNAT)"| PodmanHBBR
    ClientA -.->|"4. HTTPS/JSON (timeout 4s, fallback gracioso)<br/>Valida cota de canais / gera BR Code PIX"| API
    Web -.->|"5. HTTPS/JSON<br/>Meta VPS R$ 3.000 / PIX / Downloads"| API
```

## Resumo de Componentes
| Componente | Localização | Porta / Protocolo | Responsabilidade |
| :--- | :--- | :--- | :--- |
| Portal `desk.zettia.com.br` | Hospedagem Web (`public_html`) | HTTPS `443` | Landing page, planos Opção B, termômetro VPS, apoio PIX, Termos/LGPD e downloads AGPL-3.0 |
| Central `licencas.zettia.com.br` | Hospedagem Web (repo privado `zettia-central`) | HTTPS `443` | Licenciamento multi-produto por CNPJ, controle de canais `1/3/5/8+`, BR Code PIX e métricas (sem acesso a tela/áudio/senhas; alias legado `licenca.zettia.com.br` mantido para o ERP) |
| Sinalização `hbbs` | Servidor Linux (Podman `zettiadesk-hbbs`) | TCP `21115`, TCP/UDP `21116` | Registro de ID, teste NAT e pareamento P2P sem tráfego de mídia |
| Fallback E2E `hbbr` | Servidor Linux (Podman `zettiadesk-hbbr`) | TCP `21117` | Túnel criptografado E2E apenas quando ambos os pares estão sob NAT Simétrico/CGNAT |
| Cliente Desktop | Estações Windows / Linux | UDP/TCP dinâmico P2P | Captura de tela, entrada, UX/UI profissional (Recentes, Plano, PIX) e sessão criptografada E2E |
