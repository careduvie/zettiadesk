# 0004 — Central de Cobranças, CRUDs com Integridade Histórica e Autoatendimento dentro das Aplicações

- **Status:** Aceita
- **Data:** 2026-12-26

## Contexto
Com a central `licencas.zettia.com.br` operando em produção para o Grupo Zettia, surgiu a necessidade de:
1. Gerenciar **Clientes** (inclusive os que não usam o Zettia ERP) e **Sistemas/Módulos** licenciáveis por CRUD completo sem risco de perda de histórico fiscal/contratual/LGPD.
2. Controlar **faturas e cobranças** por cliente/produto diretamente na central.
3. Entregar o **lado do cliente 100% dentro de cada aplicação** (sem obrigar clientes a criar nova conta/senha em um portal web extra).

## Decisão
1. **Migração aditiva `ESQUEMA[4]` na central privada (`zettia-central`):**
   - `listarContas`/`detalharConta` alterados de `INNER JOIN assinaturas` para `LEFT JOIN assinaturas`.
   - Campos extras em `contas` (`nome_fantasia`, `whatsapp`, `observacao`) e `produtos` (`tipo`, `produto_pai_codigo`, `valor_base_centavos`, `atualizado_em`).
   - Nova tabela `faturas` com chave única parcial por competência (`conta_id + produto_codigo + competencia_ym`) garantindo idempotência no faturamento mensal em lote.
2. **Trava rígida de exclusão (preservação de histórico):**
   - Clientes e Sistemas/Módulos só podem ser excluídos fisicamente se possuírem zero vínculos e zero histórico; caso contrário, apenas **Inativar / Reativar**.
3. **Baixa de fatura = renovação automática + carência de 5 dias:**
   - Confirmar pagamento estende `valida_ate` automaticamente (`+30` dias mensal / `+365` dias anual).
   - Carência padrão de **5 dias** após o vencimento (`desk_carencia_dias`), exibindo aviso discreto com botão **Pagar PIX** dentro do aplicativo antes de degradar para o plano Gratuito.
4. **Autoatendimento 100% no aplicativo:**
   - Endpoints `GET /v1/cliente/resumo` e `POST /v1/cliente/faturas/{id}/pix` (aliases `/desk/v1/cliente/*`), autenticados pelo Bearer Token do dispositivo com isolamento estrito por `conta_id`.
5. **Documentação viva também na Hostinger:**
   - `deploy-central.ps1` mantém `README.md` e `docs/*.md` sincronizados em `~/zettia-central/docs/` (fora do `public_html`, `chmod 700`/`600`).

## Consequências
- **Positivas:** zero atrito para o cliente final (tudo resolvido dentro do ZettiaDesk/ERP), integridade contábil/LGPD preservada, documentação sempre atualizada junto ao servidor.
- **Negativas / Riscos:** exige baixa manual até a integração futura de Webhook PSP (colunas `gateway_provedor` e `gateway_id_externo` já preparadas).
