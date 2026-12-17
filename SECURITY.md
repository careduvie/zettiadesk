# Política de Segurança — ZettiaDesk

## Garantias Criptográficas (Criptografia Ponta a Ponta — E2E)
O ZettiaDesk preserva integralmente os mecanismos de criptografia ponta a ponta da base RustDesk/hbb_common:
- **Troca de Chaves & Sessão E2E:** Todas as sessões remotas (quadros de tela, áudio, entrada de teclado/mouse e área de transferência) utilizam criptografia assimétrica **Curve25519** e cifragem autenticada **XSalsa20-Poly305 (`NaCl`)** diretamente entre os dois computadores participantes.
- **Autenticação do Servidor de Sinalização:** O cliente valida a identidade do servidor `hbbs` por meio de assinatura/chave pública **Ed25519** (`-k _`), impedindo sequestro de sinalização por servidores não autorizados.
- **Arquitetura Zero-Knowledge & P2P Puro:** O servidor `hbbs` atua exclusivamente como ponte de sinalização inicial e *NAT Hole Punching*. Nenhum tráfego de vídeo, áudio ou senha de acesso remoto é armazenado ou descriptografado nos servidores da Zettia.

## Política de Segredos e Dados Sensíveis
- Este repositório público **não contém** endereços IP privados/públicos de infraestrutura, chaves criptográficas (`id_ed25519` / `id_ed25519.pub`), credenciais SSH ou dados de clientes.
- Parâmetros de compilação da distribuição oficial são injetados apenas em memória durante o build via **GitHub Actions Secrets** (`option_env!()`).

## Reporte de Vulnerabilidades
Caso identifique alguma falha de segurança ou quebra de conformidade criptográfica, envie os detalhes diretamente para:
- **E-mail:** `zettia@zettia.com.br`
