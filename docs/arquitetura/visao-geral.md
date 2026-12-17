# Visão Geral da Arquitetura — ZettiaDesk

```mermaid
flowchart TB
    User["Usuário Final / Técnico"] -->|"1. HTTPS :443<br/>Baixa .exe / .deb"| Web["Portal Web<br/>desk.zettia.com.br"]
    
    subgraph ServidorSinalizacao["Servidor de Sinalização Linux (Podman Rootless)"]
        Router["Borda / Roteador<br/>Port Forward 21115/21116 -> Host LAN"]
        PodmanHBBS["Podman Rootless (--network=host)<br/>zettiadesk-hbbs (1.1.16) -k _"]
        OtherContainers["Outros Serviços no Host<br/>(100% Isolados em Volumes/Processos)"]
        Router -->|"TCP 21115<br/>TCP/UDP 21116"| PodmanHBBS
    end

    ClientA["Cliente A (Windows .exe / Linux)<br/>Endpoint e pubkey injetados no CI"] -->|"2. Registro & Hole Punching<br/>(< 5 KB)"| Router
    ClientB["Cliente B (Windows .exe / Linux)<br/>Endpoint e pubkey injetados no CI"] -->|"2. Registro & Hole Punching<br/>(< 5 KB)"| Router
    ClientA <-->|"3. Tráfego 100% P2P Direto E2E<br/>(Vídeo, Áudio, Mouse/Teclado)<br/>Criptografia NaCl / Curve25519"| ClientB
```

## Resumo de Componentes
| Componente | Localização | Porta / Protocolo | Responsabilidade |
| :--- | :--- | :--- | :--- |
| Portal `desk.zettia.com.br` | Hospedagem Web (`public_html`) | HTTPS `443` | Landing page e distribuição de binários e código-fonte AGPL-3.0 |
| Sinalização `hbbs` | Servidor Linux (Podman `zettiadesk-hbbs`) | TCP `21115`, TCP/UDP `21116` | Registro de ID, teste NAT e pareamento P2P sem tráfego de mídia |
| Cliente Desktop | Estações Windows / Linux | UDP/TCP dinâmico P2P | Captura de tela, entrada e sessão criptografada ponta a ponta (E2E) |
