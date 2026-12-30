# 0006 — Gestão Unificada (`gestao.zettia.com.br`) e Fronteira de Produtos

Status: aceita
Data: 2026-12-30

## Contexto
Com a evolução do **ZettiaDesk** e a previsão de novos produtos sob a marca **Zettia** (como `ZettiaERP` e módulos futuros), surgiram dois riscos:
1. Pulverizar painéis administrativos (`desk.zettia.com.br/gestao`, etc.), duplicando cadastro de clientes, cobranças e login.
2. Misturar a vitrine pública estática/AGPL-3.0 (`desk.zettia.com.br`) com o backoffice financeiro/proprietário (`zettia-central`).

## Decisão
Adotar arquitetura unificada de três camadas com um único código e banco (`zettia-central`, SQLite `ESQUEMA[6]`):
- **Vitrines públicas independentes:** `desk.zettia.com.br` (ZettiaDesk, estático, sem link público para o painel ADM) e futuros subdomínios de outros produtos, desacoplados entre si e de `zettia.com.br`.
- **API de licenças (machine-to-machine):** `licencas.zettia.com.br` atende exclusivamente rotas REST consumidas pelos apps (`/desk/v1/*`, `/v1/cliente/*`, `/ativacoes`, `/licencas/revalidar`, `/saude`).
- **Painel ADM unificado (humanos):** `gestao.zettia.com.br` atende exclusivamente a gestão multiproduto (Clientes compartilhados, Produtos & Módulos, Cobranças/PIX, Operação ZettiaDesk com Radar de Crescimento, Semáforo de Migração para VPS na Nuvem e Pulso de Saúde do VPS local via `POST /desk/v1/infra/pulso`).
- **Isolamento absoluto:** `https://licencas.vieyrasystem.com` permanece 100% separado e intocado.

## Alternativas consideradas
- **`desk.zettia.com.br/gestao`:** descartado por misturar código estático/AGPL com backoffice proprietário e pulverizar a gestão entre produtos.
- **Um painel/banco por produto:** descartado por duplicar clientes, faturas e autenticação.

## Consequências
- **Positivas:** base única de clientes compartilhada entre produtos, zero recompilação do ZettiaDesk já publicado, custo adicional R$ 0 na Hostinger, menor exposição pública (remoção do link do painel no rodapé de `desk.zettia.com.br`) e documentação viva padronizada em `zettia-central/docs/ecossistema-zettia.md`.
- **Operacionais:** após criar o subdomínio `gestao.zettia.com.br` na Hostinger, basta ativar `'painel_host' => 'gestao.zettia.com.br'` em `~/zettia-central/dados/config.php` (enquanto vazio, `/painel` em `licencas.zettia.com.br` segue ativo sem queda).
