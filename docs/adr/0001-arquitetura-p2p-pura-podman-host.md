# 0001 — Arquitetura P2P Pura com `hbbs` em Podman Rootless (`--network=host`)

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto
O ZettiaDesk precisa conectar estações de trabalho remotas usando exclusivamente a banda de internet dos computadores envolvidos, com custo de infraestrutura próximo a zero, hospedando o portal web estático em `desk.zettia.com.br` e a sinalização em servidor Linux dedicado com Podman rootless compartilhado com outros projetos isolados.

## Decisão
1. **Separação Estrita Web vs. Sinalização:** O site estático e downloads ficam na hospedagem web (`desk.zettia.com.br`). A sinalização `hbbs` (`rustdesk/rustdesk-server:1.1.16`) roda em servidor Linux via Podman rootless sob um subdomínio DNS desacoplado (`<HOST_SINALIZACAO_HBBS>`).
2. **Podman Rootless com `--network=host`:** O container `zettiadesk-hbbs` roda com `--network=host` e volume isolado `~/zettiadesk-hbbs/data:/root:Z`.
3. **Sem `hbbr` (Relay) no MVP + Bloqueio Explícito em `src/client.rs`:** A função `request_relay` é interceptada para retornar erro imediato em PT-BR caso o Hole Punching falhe, evitando timeouts de conexão na porta `21117`.
4. **Injeção Pura via `option_env!()`:** Host de sinalização e chave pública Ed25519 são injetados apenas em tempo de compilação via GitHub Actions Secrets (`ZETTIA_RENDEZVOUS_SERVER` e `ZETTIA_RS_PUB_KEY`), garantindo zero exposição de infraestrutura ou chaves no repositório público e mantendo conformidade integral com a GNU AGPL-3.0.

## Alternativas Consideradas
- **Rodar `hbbs` em PHP/Node na hospedagem compartilhada:** Descartada; hospedagens compartilhadas bloqueiam portas `21115/21116` e UDP arbitrário, e o protocolo nativo do RustDesk é Protobuf sobre TCP/UDP, não HTTP.
- **Podman em modo `bridge` (`slirp4netns` com `-p 21116:21116/udp`):** Descartada; o proxy de rede rootless reescreve o IP de origem dos pacotes UDP, quebrando o teste de NAT e o Hole Punching.

## Consequências
- **Positivas:** Consumo de banda residual (~80 bytes por heartbeat, <5 KB por pareamento), isolamento total em relação aos demais containers do host, e portabilidade para migrar o servidor `hbbs` no futuro apenas atualizando DNS.
- **Negativas / Riscos:** Caso ambos os clientes estejam simultaneamente atrás de NAT Simétrico estrito (ex.: 4G + firewall corporativo), não haverá fallback de relay neste MVP.
