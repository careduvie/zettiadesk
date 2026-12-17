# Backlog do Produto — ZettiaDesk (MoSCoW)

## US-001 — Sinalização P2P Isolada em Podman (`hbbs`)
- **Como** administrador de infraestrutura da Zettia, **quero** rodar apenas o servidor `hbbs` isolado em container Podman, **para** parear clientes com custo mínimo de nuvem e sem conflito com outros projetos no host.
- **Regras de Negócio:**
  - `RN-01`: Autenticação obrigatória por chave pública (`hbbs -k _`).
  - `RN-02`: Rede `--network=host` para preservar `IP:Porta` real no UDP Hole Punching.
- **Critérios de Aceite:**
  - Dado o container `zettiadesk-hbbs` em execução, quando um cliente envia heartbeat UDP na porta `21116`, então o servidor registra o ID e responde sem rotear tráfego de tela.
- **Prioridade:** `Must`

## US-002 — Cliente Portátil Windows e Desktop Linux sem Configuração
- **Como** usuário final leigo, **quero** abrir um único `.exe` portátil sem precisar instalar nem configurar servidor/chave, **para** receber suporte remoto em segundos.
- **Regras de Negócio:**
  - `RN-03`: Endereço do servidor de sinalização (`ZETTIA_RENDEZVOUS_SERVER`) e chave pública (`ZETTIA_RS_PUB_KEY`) injetados exclusivamente em tempo de compilação via `option_env!()`.
  - `RN-04`: Interface simplificada contendo apenas *Seu ID*, *Senha*, *Conectar a um parceiro* e status de conexão.
- **Critérios de Aceite:**
  - Dado o executável `zettiadesk.exe` (ou instalador `zettiadesk.deb`), quando aberto sem privilégios de administrador no Windows ou instalado no Linux, então exibe o ID conectado ao servidor configurado sem solicitar ajustes técnicos e com nome/ícone **ZettiaDesk**.
- **Prioridade:** `Must`

## US-003 — Contingência E2E (`hbbr`) sob Bloqueio CGNAT / NAT Simétrico
- **Como** usuário remoto, **quero** que o sistema tente P2P direto primeiro e use túnel criptografado `hbbr` automaticamente se ambos os lados estiverem em NAT Simétrico/CGNAT, **para** não ficar sem conexão em redes móveis ou corporativas restritas.
- **Critérios de Aceite:**
  - Dado que o Hole Punching falhou entre dois pares em NAT Simétrico, quando o núcleo Rust receber `RelayResponse`, então fecha a sessão via `hbbr` (`21117/TCP`) mantendo criptografia ponta a ponta (`Curve25519`/`NaCl`).
- **Prioridade:** `Must`

## US-004 — Portal Oficial de Download (`desk.zettia.com.br`)
- **Como** cliente Zettia, **quero** acessar `https://desk.zettia.com.br` e baixar automaticamente a versão do meu sistema operacional, **para** iniciar o suporte sem dúvida sobre qual arquivo escolher.
- **Prioridade:** `Must` (Fase 1 Windows/Linux) | `Could` (Fase 2 Android/macOS)
