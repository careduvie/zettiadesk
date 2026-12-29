# Fallback Firewall HTTPS/WSS 443 (Caddy + Cloudflare Tunnel)

Este runbook documenta como ativar a ponte **`wss://ws.zettia.com.br`** (porta `443 / TLS`) para clientes atrás de firewalls corporativos que bloqueiam as portas altas `21115–21117`, mantendo o modo padrão **P2P direto (`21116`)** para todos os demais usuários.

> **Importante:** não aplique nada durante um atendimento ativo. Os passos abaixo não exigem reiniciar os containers `hbbs`/`hbbr`.

## 1. Instalar o listener local no Caddy (sem conflito com 80/443)

No servidor onde rodam `zettiadesk-hbbs` (escutando `21116` e `21118`) e `zettiadesk-hbbr` (escutando `21117` e `21119`):

```bash
sudo cp infra/vps/zettiadesk-ws.caddy /etc/caddy/sites/zettiadesk-ws.caddy
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
curl -fsS http://127.0.0.1:21120/health
```

Saída esperada: `ok`.

## 2. Publicar `ws.zettia.com.br` via Cloudflare Tunnel (gratuito)

1. No painel **Cloudflare Zero Trust → Networks → Tunnels**, crie um túnel (ex.: `zettiadesk-ws`).
2. Instale o `cloudflared` no servidor usando o token gerado pela Cloudflare (mantenha o token fora de repositórios Git).
3. Adicione uma **Public Hostname** no túnel:
   - **Subdomain:** `ws`
   - **Domain:** `zettia.com.br`
   - **Service:** `HTTP` → `127.0.0.1:21120`
4. Teste a borda pública:
   ```bash
   curl -i https://ws.zettia.com.br/health
   ```
   Deve responder `HTTP 200` com corpo `ok` (via IP Anycast da Cloudflare, sem expor o IP de origem).

> **Observação sobre plano gratuito Cloudflare:** mantenha o `P2P Direto` como padrão e use `ws.zettia.com.br` apenas como fallback para redes com firewall restrito até migrar para VPS em nuvem.

## 3. Ativar no Painel Administrativo (sem recompilar o app)

1. Atualize a Zettia Central (`deploy-central.ps1`).
2. Acesse `https://licencas.zettia.com.br/painel/desk`.
3. Na seção **Infraestrutura P2P & Firewall (HTTPS/WSS 443)**:
   - **Host P2P Padrão (porta 21116):** `p2p.zettia.com.br`
   - **Host Firewall / WebSocket (HTTPS 443):** `ws.zettia.com.br`
   - Marque **Ativar fallback automático HTTPS/WSS 443**.
   - Clique em **Salvar infraestrutura**.
4. Valide o endpoint público:
   ```bash
   curl -fsS https://licencas.zettia.com.br/desk/v1/public/infra
   ```

## 4. Migração futura para VPS na nuvem (zero recompilação)

1. Suba `hbbs` e `hbbr` com a **mesma chave privada/pública (`id_ed25519` / `id_ed25519.pub`)** no novo VPS.
2. Aponte o DNS `p2p.zettia.com.br` para o novo VPS (ou troque o destino do túnel Cloudflare para o novo servidor).
3. Se usar novos subdomínios `*.zettia.com.br`, basta atualizar no painel `/painel/desk` — todos os clientes instalados passam a ler os novos hosts automaticamente mantendo a verificação criptográfica `RS_PUB_KEY`.
