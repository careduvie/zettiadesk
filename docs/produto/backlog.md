# Backlog do Produto — ZettiaDesk (MoSCoW)

## US-001 — Sinalização P2P Isolada em Podman (`hbbs`)
- **Como** administrador de infraestrutura da Zettia, **quero** rodar o servidor `hbbs` isolado em container Podman, **para** parear clientes com custo mínimo de nuvem e sem conflito com outros projetos no host.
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
  - `RN-04`: Interface simplificada contendo apenas *Seu ID*, *Senha*, *Conectar a um parceiro*, *Recentes* e status de conexão.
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

## US-005 — Licenciamento Multi-Produto por Canais Simultâneos (Opção B)
- **Como** empresa de suporte, **quero** ativar minha chave/código por CNPJ no ZettiaDesk e acompanhar quantos canais simultâneos estão em uso, **para** atender vários clientes ao mesmo tempo com custo justo em Reais.
- **Regras de Negócio:**
  - `RN-05`: O cliente final que recebe suporte nunca precisa de conta ou licença; o limite conta apenas sessões ativas de saída.
  - `RN-06`: Grade Opção B (anual -20%): Gratuito (1 canal, R$ 0), Plus (3 canais, R$ 49/mês), Profissional (5 canais, R$ 79/mês), Enterprise (8+ canais, R$ 119/mês + R$ 14/canal extra).
  - `RN-07`: Resiliência: timeout (> 4s) ou indisponibilidade da API não bloqueia suporte emergencial.
  - `RN-08`: Contrato mínimo de **12 meses** (`fidelidade_ate`) com **cancelamento grátis em 7 dias corridos** (`arrependimento_ate`, CDC Art. 49) e registro de aceite **LGPD**.
  - `RN-09`: Tempo de ativação do código (`expira_em`) separado do tempo de atividade do plano (`valida_ate`); cadastro automático por CNPJ via BrasilAPI (fallback ReceitaWS).
- **Critérios de Aceite:**
  - Dado um usuário Gratuito com 1 sessão ativa, quando tentar abrir uma 2ª conexão simultânea, então o app exibe modal de upgrade com os planos Opção B.
  - Dado um assinante Profissional (5 canais) com 4 sessões ativas, quando abrir a 5ª, então conecta normalmente; ao encerrar ou expirar TTL (90s), o slot é liberado.
- **Prioridade:** `Must`

## US-006 — Apoio Comunitário via PIX (R$ 8,00 editável) & Meta VPS R$ 3.000,00
- **Como** usuário ou apoiador do ZettiaDesk, **quero** contribuir via PIX com R$ 8,00 (ou qualquer valor livre ≥ R$ 1,00) e acompanhar o progresso da meta de R$ 3.000,00 para VPS na nuvem, **para** sustentar a gratuidade do projeto.
- **Regras de Negócio:**
  - `RN-10`: Botão discreto `♥ Apoiar projeto` no rodapé visível para **todos** os planos (gratuitos e assinantes).
  - `RN-11`: Modal automático pós-sessão apenas no plano Gratuito após conexões ≥ 60 segundos; sempre com botão claro **"Agora não / Fechar"**.
  - `RN-12`: Valor pré-preenchido em R$ 8,00, atalhos multiplicadores (`R$ 8`, `R$ 16`, `R$ 40`, `R$ 80`) e campo livre gerando BR Code EMV válido com CRC16-CCITT e Copia e Cola.
- **Prioridade:** `Must`

## US-007 — UX/UI Profissional e Prática para Suporte Remoto (Desktop)
- **Como** técnico de suporte, **quero** uma interface limpa, confiável e ágil com acesso rápido aos últimos clientes atendidos e indicador discreto de plano, **para** prestar suporte em segundos.
- **Critérios de Aceite:**
  - Painel de Conexões Recentes & Favoritos com apelido editável e reconexão em 1 clique, pílula `Plano • X/Y`, diálogo de Licença por CNPJ + Código, diálogo PIX e diálogo Sobre (AGPL-3.0).
- **Prioridade:** `Must`

## US-008 — Portal Comercial, Transparência, Termos & LGPD
- **Como** visitante ou gestor, **quero** visualizar planos Opção B (Mensal/Anual -20%), termômetro da meta R$ 3.000,00, modal PIX, Termos de Uso (12 meses / 7 dias CDC) e Política de Privacidade LGPD em `desk.zettia.com.br`, **para** contratar ou apoiar com total confiança.
- **Prioridade:** `Must`

## US-009 — CRUDs com Trava Histórica, Cobranças e Autoatendimento no App
- **Como** administrador da Zettia, **quero** gerenciar Clientes (com ou sem ERP), Sistemas/Módulos e Faturas na central `licencas.zettia.com.br`, **para** faturar de forma idempotente e renovar licenças automaticamente na baixa.
- **Como** cliente licenciado, **quero** consultar minhas faturas e pagar via PIX diretamente dentro do ZettiaDesk (com carência de 5 dias), **para** não precisar de outro login/senha.
- **Regras de Negócio:**
  - `RN-13`: Clientes e Sistemas/Módulos com histórico ou vínculos não podem ser excluídos — apenas inativados/reativados.
  - `RN-14`: Geração mensal de faturas é idempotente por competência; confirmar pagamento estende `valida_ate` automaticamente.
  - `RN-15`: Documentação viva da central mantida também em `~/zettia-central/docs/` na Hostinger (fora do `public_html`).
- **Prioridade:** `Must`
