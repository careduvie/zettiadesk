# 0003 — Modelo Comercial Open-Core, Central Multi-Produto (`licencas.zettia.com.br`), Apoio PIX e LGPD

- **Status:** Aceita
- **Data:** 2026-12-26

## Contexto
Com a Fase 1 (MVP Windows `.exe` portátil e Linux `.deb`) operacional e validada, o ZettiaDesk precisa evoluir para um produto sustentável comercialmente sem violar a licença **GNU AGPL-3.0**, sem expor dados sensíveis ou segredos no repositório público e mantendo a garantia de criptografia ponta a ponta (E2E Zero-Knowledge).

Além disso, a Zettia já opera em produção a central de licenças proprietária **`Zettia\Central`** (PHP 8.2 + SQLite, originalmente publicada em `https://licenca.zettia.com.br` para o Zettia ERP), sendo padronizada no subdomínio oficial **`https://licencas.zettia.com.br`** — mantendo o alias legado `licenca.zettia.com.br` ativo em paralelo para zero quebra nas instalações existentes do ERP.

## Decisão
1. **Grade Comercial por Conexões Simultâneas (Opção B):**
   - O cliente final que recebe suporte nunca precisa de conta ou licença; o limite conta apenas sessões ativas de **saída** da licença do técnico/empresa.
   - **Gratuito:** R$ 0 • até **1** conexão simultânea • modal gentil de apoio PIX pós-sessão (≥ 60s).
   - **Plus:** R$ 49,00/mês (R$ 39,20/mês no anual, -20%) • até **3** conexões simultâneas • sem pop-up automático de apoio.
   - **Profissional:** R$ 79,00/mês (R$ 63,20/mês no anual, -20%) • até **5** conexões simultâneas • ativação por CNPJ e gestão multi-técnico.
   - **Enterprise:** a partir de R$ 119,00/mês (R$ 95,20/mês no anual, -20%) • **8** conexões simultâneas (+R$ 14,00/mês por canal extra) • auditoria e prioridade de infraestrutura.
2. **Central Multi-Produto Privada (`https://licencas.zettia.com.br` — Migração Aditiva `ESQUEMA[3]`):**
   - Mantida em repositório privado separado (`zettia-central`), fora do repositório público AGPL-3.0 ([ADR 0002](0002-fronteira-agpl-servicos-comerciais-e-e2e.md)).
   - Todas as tabelas legadas do ERP (`contas`, `assinaturas`, `codigos_ativacao`, `licencas_emitidas`, `eventos`, `limites`, `administradores`, `sessoes_painel`) e rotas (`/saude`, `/ativacoes`, `/licencas/revalidar`, `/painel`) permanecem 100% intactas.
   - Novas tabelas aditivas (`produtos`, `assinaturas_produtos`, `codigos_ativacao_produtos`, `dispositivos_ativados`, `desk_sessoes_ativas`, `desk_apoios_pix`, `desk_config_meta`, `desk_downloads_eventos`) e rotas `/desk/v1/*`.
   - Autenticação por **CNPJ** com auxílio de cadastro automático via API pública (**BrasilAPI**, com fallback **ReceitaWS**), separação clara entre **tempo de ativação do código** (`expira_em`) e **tempo de atividade do plano** (`valida_ate`).
3. **Contratos, CDC e LGPD:**
   - Contrato mínimo de **12 meses** (`fidelidade_ate`) a partir da data de contratação.
   - Garantia de **cancelamento grátis em até 7 dias corridos** (`arrependimento_ate`), nos termos do Art. 49 do CDC.
   - Conformidade integral com a **LGPD (Lei nº 13.709/2018)**: registro de aceite (`aceite_lgpd_em`, versão e hash do IP), minimização de dados, hashes anonimizados para telemetria de downloads/sessões e preservação absoluta do E2E Zero-Knowledge.
4. **Apoio Comunitário via PIX & Meta VPS R$ 3.000,00:**
   - Botão discreto **`♥ Apoiar projeto`** no rodapé do app disponível para **todos** os usuários (gratuitos e assinantes), sem poluir a tela principal.
   - Modal automático pós-sessão apenas no plano **Gratuito** (duração ≥ 60s), sempre com opção clara **"Agora não / Fechar"**.
   - Valor pré-preenchido em **R$ 8,00** editável/multiplicável dentro do modal (qualquer valor ≥ R$ 1,00), regenerando o **BR Code EMV padrão Banco Central (CRC16-CCITT)** e o **Copia e Cola** na hora, com exibição da barra transparente **`Meta VPS: R$ X / R$ 3.000,00`**.
   - Arquitetura pronta para evolução futura de confirmação manual no painel para Webhook automático de PSP PIX.
5. **Conformidade AGPL-3.0 & Resiliência de Suporte:**
   - O endpoint `ZETTIA_LICENSE_API_URL` é injetado exclusivamente em tempo de compilação no CI oficial; forks compilados sem essa variável continuam operando normalmente em modo self-hosted.
   - Nenhuma chave PIX, credencial, token ou lógica proprietária reside neste repositório público.
   - Em caso de timeout (> 4s) ou indisponibilidade da API de licenças, o cliente degrada graciosamente permitindo a conexão local (nunca bloqueia um atendimento emergencial).
6. **Responsabilidade Exclusiva do Usuário/Empresa e Armazenamento Próprio de Gravações (LGPD):**
   - Caso uma empresa opte por gravar atendimentos remotos para fins de auditoria interna ou LGPD, o armazenamento deverá ocorrer **exclusivamente em infraestrutura própria do cliente** (estação local, servidor próprio ou nuvem/OneDrive da própria empresa), **jamais** nos servidores da Zettia.
   - A Zettia não recebe, não transita nem armazena vídeos, áudio, telas ou arquivos transferidos durante as sessões remotas (arquitetura E2E Zero-Knowledge).
   - Qualquer ato praticado durante o uso da ferramenta — incluindo gravação sem consentimento do titular, cópia, transferência ou exclusão indevida de arquivos, ou qualquer prática ilegal/antiética — é de **única e exclusiva responsabilidade do usuário, técnico ou empresa** (em plano pago ou gratuito), com isenção integral e expressa da Zettia.

## Alternativas Consideradas
- **Criar uma segunda API/banco separado em `desk.zettia.com.br/api/`:** Descartada; duplicaria gestão de contas por CNPJ, autenticação 2FA e auditoria já resolvidas pela central `licencas.zettia.com.br` (com alias legado `licenca.zettia.com.br` mantido para o ERP).
- **Embutir rastreamento oculto no código aberto para saber quem clonou/recompilou:** Descartada; inviável tecnicamente em software aberto, risco de falso-positivo em antivírus e conflito com a LGPD e o espírito da AGPL-3.0.
- **Bloquear conexões simultâneas apenas no cliente:** Descartada como estratégia de longo prazo; a validação ocorre centralmente na API (e futuramente na borda do VPS pós-meta).

## Consequências
- **Positivas:** reaproveitamento seguro da central existente com 2FA TOTP, experiência de usuário madura e profissional, monetização transparente e sustentável no mercado brasileiro, e conformidade jurídica (AGPL-3.0, CDC e LGPD).
- **Negativas / Riscos:** exige acompanhamento da confirmação manual de apoios PIX no painel até a integração futura de Webhook PSP; a migração em produção requer backup prévio e validação da versão do esquema SQLite.
