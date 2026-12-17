# ZettiaDesk

**Acesso remoto P2P direto, minimalista e criptografado de ponta a ponta (E2E)** — portal oficial em [desk.zettia.com.br](https://desk.zettia.com.br).

O **ZettiaDesk** nasceu sobre a base de código aberto do [RustDesk](https://github.com/rustdesk/rustdesk) (`1.5.5`) sob a licença **GNU Affero General Public License v3.0 (AGPL-3.0)** e evolui segundo as diretrizes de arquitetura e qualidade de engenharia da Zettia ([`agents.md`](agents.md) e [`docs/`](docs/)).

---

## Princípios Arquiteturais

1. **P2P Prioritário com Fallback `hbbr` E2E (`21117/TCP`):** O servidor `hbbs` executa descoberta e *NAT Hole Punching* para que o tráfego de vídeo, áudio, teclado e mouse flua diretamente entre os micros sempre que o NAT permitir; quando ambos os pares estão em NAT Simétrico/CGNAT incompatível, o `hbbr` atua como túnel criptografado E2E de contingência.
2. **Criptografia Ponta a Ponta (E2E) Inegociável:** Toda sessão mantém criptografia ponta a ponta (`Curve25519` / `NaCl`) e verificação Ed25519 do servidor de sinalização (veja [`SECURITY.md`](SECURITY.md)).
3. **Configuração Zero para o Usuário Final:** Endereço do servidor de sinalização e chave pública são embutidos apenas em tempo de compilação via `option_env!()` (`ZETTIA_RENDEZVOUS_SERVER` e `ZETTIA_RS_PUB_KEY`), sem hardcode de infraestrutura ou segredos neste repositório.
4. **Interface Simplificada:** A UI desktop exibe exclusivamente o essencial para suporte ágil: **Seu ID**, **Senha**, **Conectar a um parceiro** e status da conexão.
5. **Fronteira para Serviços Futuros:** Eventuais serviços comerciais com dados de clientes, faturamento ou ERP serão desenvolvidos em repositórios privados independentes e consumidos via contratos HTTPS/REST, preservando 100% aberto o código derivado sob AGPL-3.0 (veja [ADR 0002](docs/adr/0002-fronteira-agpl-servicos-comerciais-e-e2e.md)).

---

## Estrutura do Repositório

```text
zettiadesk/
├── .github/workflows/       # Pipeline GitHub Actions (Windows .exe portátil, Linux .deb e fonte AGPL-3.0)
├── client-customizer/       # Scripts idempotentes de customização White-Label, ícones e testes unitários
├── docs/                    # Visão do produto, backlog, ADRs, arquitetura, runbook DevOps e plano de QA
├── infra/
│   ├── hostinger/           # Script de publicação estática do portal web (lê credenciais do .env local)
│   └── podman/              # Scripts de implantação rootless do hbbs (--network=host) e UFW
├── web/                     # Portal oficial desk.zettia.com.br + texto integral da licença AGPL-3.0
├── LICENSE                  # Texto integral GNU AGPL-3.0
├── NOTICE                   # Atribuição upstream RustDesk, log de modificações e aviso de marca
└── SECURITY.md              # Política de criptografia E2E e reporte responsável
```

---

## Como Compilar Sua Própria Instância

### 1. Subir Sinalização (`hbbs`) e Fallback E2E (`hbbr`) em Podman Rootless
```bash
bash infra/podman/deploy-hbbs.sh
sudo bash infra/podman/liberar-ufw.sh
```
Anote a chave pública exibida (`id_ed25519.pub`) e libere no roteador as portas `21115/TCP`, `21116/TCP`, `21116/UDP` e `21117/TCP`.

### 2. Validar o Customizador Localmente
```bash
python -m unittest discover -s client-customizer/tests -v
```

### 3. Compilar via GitHub Actions
1. Faça um fork deste repositório.
2. Em **Settings → Secrets and variables → Actions**, cadastre:
   - `ZETTIA_RENDEZVOUS_SERVER`: domínio ou IP do seu servidor `hbbs`.
   - `ZETTIA_RS_PUB_KEY`: conteúdo da sua `id_ed25519.pub`.
3. Execute o workflow **Build ZettiaDesk MVP (Windows Portátil & Linux)** na aba **Actions**. Ele produzirá `zettiadesk.exe`, `zettiadesk.deb` e `ZettiaDesk-Source-AGPLv3.tar.gz`.

---

## Conformidade Legal (GNU AGPL-3.0) & Aviso de Marca

- Este software é distribuído sob os termos da licença **GNU Affero General Public License v3.0** ([`LICENSE`](LICENSE)).
- Todas as atribuições de direitos autorais originais do RustDesk, o registro das modificações feitas pela Zettia e a declaração de independência de marcas constam no arquivo [`NOTICE`](NOTICE).
