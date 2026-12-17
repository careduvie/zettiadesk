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
  - Dado o executável `ZettiaDesk-Portable-x64.exe`, quando aberto sem privilégios de administrador, então exibe o ID conectado ao servidor configurado sem solicitar ajustes técnicos.
- **Prioridade:** `Must`

## US-003 — Falha Rápida e Amigável sob Bloqueio CGNAT/Firewall
- **Como** usuário remoto, **quero** receber uma mensagem clara em português se a rede bloquear conexão P2P direta, **para** não ficar preso em carregamento infinito tentando usar relay inexistente.
- **Critérios de Aceite:**
  - Dado que o Hole Punching falhou entre dois pares, quando o núcleo Rust acionar `request_relay`, então a tentativa aborta imediatamente com alerta claro em PT-BR sem conectar na porta `21117`.
- **Prioridade:** `Must`

## US-004 — Portal Oficial de Download (`desk.zettia.com.br`)
- **Como** cliente Zettia, **quero** acessar `https://desk.zettia.com.br` e baixar automaticamente a versão do meu sistema operacional, **para** iniciar o suporte sem dúvida sobre qual arquivo escolher.
- **Prioridade:** `Must` (Fase 1 Windows/Linux) | `Could` (Fase 2 Android/macOS)
