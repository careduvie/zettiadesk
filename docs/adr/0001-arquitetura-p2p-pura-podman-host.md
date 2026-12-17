# 0001 — Arquitetura P2P Pura com `hbbs` em Podman Rootless (`--network=host`)

- **Status:** Aceita (Atualizada em 2026-12-17 para incluir fallback E2E `hbbr`)
- **Data:** 2026-12-17

## Contexto
O ZettiaDesk precisa conectar estações de trabalho remotas usando prioritariamente a banda de internet dos computadores envolvidos, com custo de infraestrutura próximo a zero, hospedando o portal web estático em `desk.zettia.com.br` e a sinalização/fallback em servidor Linux dedicado com Podman rootless compartilhado com outros projetos isolados.

## Decisão
1. **Separação Estrita Web vs. Sinalização/Relay:** O site estático e downloads ficam na hospedagem web (`desk.zettia.com.br`). Os containers `zettiadesk-hbbs` e `zettiadesk-hbbr` (`rustdesk/rustdesk-server:1.1.16`) rodam no servidor Linux via Podman rootless sob um subdomínio DNS desacoplado (`<HOST_SINALIZACAO_HBBS>`).
2. **Podman Rootless com `--network=host`:** Ambos os containers rodam com `--network=host` e volume compartilhado `~/zettiadesk-hbbs/data:/root:z` (mesma chave Ed25519 `-k _`).
3. **P2P Prioritário + Fallback `hbbr` (`21117/TCP`) E2E:** Em redes com NAT compatível, `ALWAYS_USE_RELAY=N` garante tráfego 100% P2P direto. Quando ambos os pares estiverem sob NAT Simétrico/CGNAT (caso validado em produção em 2026-12-17), o cliente utiliza `zettiadesk-hbbr` como túnel criptografado ponta a ponta (`Curve25519` / `NaCl`). O bloqueio estrito de relay em `src/client.rs` permanece disponível via flag opcional `--strict-no-relay`.
4. **Injeção Pura via `option_env!()`:** Host de sinalização e chave pública Ed25519 são injetados apenas em tempo de compilação via GitHub Actions Secrets (`ZETTIA_RENDEZVOUS_SERVER` e `ZETTIA_RS_PUB_KEY`), garantindo zero exposição de infraestrutura ou chaves no repositório público e mantendo conformidade integral com a GNU AGPL-3.0.

## Alternativas Consideradas
- **Rodar `hbbs` em PHP/Node na hospedagem compartilhada:** Descartada; hospedagens compartilhadas bloqueiam portas `21115/21116/21117` e UDP arbitrário, e o protocolo nativo do RustDesk é Protobuf sobre TCP/UDP, não HTTP.
- **Podman em modo `bridge` (`slirp4netns` com `-p 21116:21116/udp`):** Descartada; o proxy de rede rootless reescreve o IP de origem dos pacotes UDP, quebrando o teste de NAT e o Hole Punching.

## Consequências
- **Positivas:** P2P direto sempre que possível, 100% de conectividade mesmo quando ambos os lados estão em CGNAT/NAT Simétrico, criptografia ponta a ponta preservada no túnel de fallback, e isolamento total em relação aos demais containers do host.
- **Negativas / Riscos:** Requer abertura da porta adicional `21117/TCP` no firewall/roteador e pequeno consumo de banda no servidor exclusivamente durante sessões que exigirem relay.
