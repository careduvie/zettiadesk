# Runbook de Implantação e Operação — ZettiaDesk

## 1. Configuração de Rede Externa (DNS e Roteador)

### 1.1. DNS
1. **Subdomínio Web (`desk.zettia.com.br`):** Apontado para a hospedagem web do portal estático.
2. **Subdomínio Sinalizador P2P (`<HOST_SINALIZACAO_HBBS>`):**
   - Criar registro **`CNAME`** (ou **`A`** se IPv4 fixo) apontando para o endereço público do servidor de sinalização.
   - **Proxy Cloudflare (se utilizado):** obrigatoriamente desligado (**DNS Only / Nuvem Cinza**), pois proxies HTTP bloqueiam portas `21115` e `21116` e tráfego UDP.

### 1.2. Port Forwarding no Roteador (quando atrás de NAT)
Configure o redirecionamento `1:1` para o `<IP_LAN_SERVIDOR>`:

| Regra | Protocolo | Porta Externa | IP Interno | Porta Interna |
| :---: | :---: | :---: | :---: | :---: |
| 1 | TCP | `21115` | `<IP_LAN_SERVIDOR>` | `21115` |
| 2 | TCP | `21116` | `<IP_LAN_SERVIDOR>` | `21116` |
| `3` | UDP | `21116` | `<IP_LAN_SERVIDOR>` | `21116` |
| `4` | TCP | `21117` | `<IP_LAN_SERVIDOR>` | `21117` |

> Mantenha reserva DHCP por MAC Address para evitar alteração do IP interno do servidor. A porta `21117/TCP` habilita o fallback criptografado E2E (`hbbr`) apenas quando ambos os clientes estão em NAT Simétrico/CGNAT.

## 2. Firewall UFW e Containers Podman no Servidor Linux
Execute o deploy dos containers `hbbs` e `hbbr` em Podman rootless (`--network=host`, `--restart=always`):

```bash
bash infra/podman/deploy-hbbs.sh
sudo bash infra/podman/liberar-ufw.sh
```

### Manutenção e Backup da Chave
- **Ver status e logs:**
  ```bash
  podman ps
  podman logs --tail 50 zettiadesk-hbbs
  podman logs --tail 50 zettiadesk-hbbr
  ```
- **Visualizar chave pública (para configurar no GitHub Secret `ZETTIA_RS_PUB_KEY`):**
  ```bash
  cat ~/zettiadesk-hbbs/data/id_ed25519.pub
  ```
- **Backup de Desastre:** Guarde cópia criptografada offline de `~/zettiadesk-hbbs/data/id_ed25519` e `id_ed25519.pub`. Nunca comite chaves em repositórios Git.

## 3. Secrets no GitHub Actions e Deploy Web
1. No repositório GitHub (**Settings → Secrets and variables → Actions**), cadastre:
   - `ZETTIA_RENDEZVOUS_SERVER`: domínio público configurado para o `hbbs`.
   - `ZETTIA_RS_PUB_KEY`: string Base64 de `id_ed25519.pub`.
2. Para publicar o portal web em `desk.zettia.com.br`, copie `.env.example` para `.env`, preencha suas credenciais SSH locais (não versionadas) e execute:
   ```powershell
   .\infra\hostinger\deploy-web.ps1
   ```
3. Ao publicar novos executáveis em `web\downloads\`, inclua também o artefato `ZettiaDesk-Source-AGPLv3.tar.gz` correspondente gerado pelo mesmo workflow para manter conformidade contínua com a GNU AGPL-3.0.
