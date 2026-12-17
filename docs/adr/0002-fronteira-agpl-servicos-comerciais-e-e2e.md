# 0002 — Fronteira Legal AGPL-3.0 para Serviços Comerciais e Garantia de Criptografia E2E

- **Status:** Aceita
- **Data:** 2026-12-17

## Contexto
O ZettiaDesk adota o código aberto do RustDesk (`1.5.5`, licença **GNU AGPL-3.0**) como base inicial para acelerar o MVP, mas evoluirá segundo as diretrizes próprias da engenharia Zettia (`AGENTS.md`). Futuramente, a Zettia poderá criar serviços comerciais de valor agregado (gestão de clientes, licenciamento, auditoria de chamados, integração com ERP e autenticação corporativa) que **não devem expor dados de clientes, segredos operacionais ou infraestrutura privada** em repositórios públicos.

## Decisão
1. **Todo o código derivado do cliente e sua customização permanece 100% aberto sob GNU AGPL-3.0:**
   - Este repositório (`careduvie/zettiadesk`) e todo código compilado derivado do núcleo RustDesk/Flutter são mantidos publicamente acessíveis com texto integral da licença (`LICENSE`) e créditos/modificações (`NOTICE`).
2. **Fronteira estrita de microsserviços para futuras camadas comerciais (Open-Core Boundary):**
   - Serviços proprietários da Zettia (cadastro de empresas/clientes, faturamento, gestão de licenças, integrações ERP, tokens e dados sujeitos à LGPD) **não** serão incorporados nem linkados estaticamente dentro dos binários ou do código derivado do RustDesk.
   - Esses serviços viverão em **repositórios privados independentes**, escritos do zero, expostos como APIs externas independentes consumidas apenas por protocolos padrão de rede (**HTTPS / JSON REST** com contratos bem definidos).
   - **Proibição de segredos em código aberto:** IPs internos, credenciais de banco, chaves privadas, endpoints administrativos e dados de clientes jamais entram neste repositório; quando parâmetros públicos de build são necessários (como endereço do sinalizador e chave pública Ed25519), são injetados apenas por variáveis de ambiente no pipeline de CI (`option_env!()`).
3. **Garantia Inegociável de Criptografia Ponta a Ponta (E2E Zero-Knowledge):**
   - Nenhuma evolução futura pode enfraquecer, contornar ou intermediar a criptografia ponta a ponta da sessão remota (`Curve25519` + `XSalsa20-Poly305` via `NaCl` + autenticação de servidor `Ed25519`).
   - Servidores de sinalização ou eventuais APIs comerciais da Zettia **jamais** devem receber, armazenar ou descriptografar chaves de sessão E2E, quadros de tela, áudio ou conteúdo da área de transferência.

## Consequências
- **Positivas:** Conformidade jurídica sólida com a GNU AGPL-3.0 e LGPD, proteção integral da privacidade dos usuários finais e separação limpa de responsabilidades entre o cliente P2P aberto e a plataforma comercial da Zettia.
- **Obrigações contínuas:** Toda alteração futura feita neste repositório deve passar por revisão de código verificando ausência de segredos/dados sensíveis e manutenção da criptografia E2E.
