# Plano de Testes e Homologação — ZettiaDesk

## 1. Testes Automatizados Locais (Customizador White-Label)
- **Comando:** `python -m unittest discover -s client-customizer/tests -v`
- **Cobertura:**
  - Configuração pura via `option_env!()` (`ZETTIA_RENDEZVOUS_SERVER`, `ZETTIA_RS_PUB_KEY` e `ZETTIA_LICENSE_API_URL`) e `APP_NAME` em `libs/hbb_common/src/config.rs` e `flutter/lib/zettiadesk/zettia_build_config.dart`, sem expor hosts, chaves ou URLs no código-fonte.
  - Suporte ao modo padrão P2P prioritário com fallback `hbbr` E2E (e flag opcional `--strict-no-relay` em `src/client.rs`).
  - Paleta Zettia (`#10b981`) em `flutter/lib/common.dart`.
  - UX/UI profissional (`desktop_tab_page.dart`, `desktop_home_page.dart`, `connection_page.dart`, `remote_tab_page.dart`, `common.dart` e módulo `flutter/lib/zettiadesk/`).
  - Idempotência dupla (reaplicação não duplica alterações) e detecção de quebra de âncora.

## 2. Testes Automatizados da Central Privada (`zettia-central`)
- **Comando:** `php tests/run_tests.php` (no repositório privado `zettia-central`)
- **Cobertura:**
  - Regressão 100% das rotas/serviços legados do ERP (`criarConta`, `ativar`, `revalidar`, `definirBloqueio`).
  - Migração aditiva `ESQUEMA[1] -> [2] -> [3]` em SQLite temporário.
  - Consulta de CNPJ (BrasilAPI + fallback ReceitaWS com mock).
  - Gerador BR Code EMV PIX com validação de CRC16-CCITT para múltiplos valores (`R$ 1`, `R$ 8`, `R$ 100`, `R$ 1.000`).
  - Contrato mínimo 12 meses (`fidelidade_ate`), cancelamento grátis dentro de 7 dias (`arrependimento_ate`, CDC Art. 49), bloqueio de cancelamento grátis após 7 dias, registro LGPD e tempo de ativação do código vs. atividade do plano.
  - Limite de conexões simultâneas (`1` Gratuito, `3` Plus, `5` Profissional, `8` Enterprise), idempotência `sessao_uuid`, TTL 90s, regra `mostrar_modal_pix` e termômetro `R$ 3.000,00`.

## 3. Matriz de Homologação em Produção (End-to-End)

| ID | Cenário | Pré-condição | Ação | Resultado Esperado |
| :--- | :--- | :--- | :--- | :--- |
| **QA-01** | Registro sem configuração | `zettiadesk-hbbs` ativo + firewall/roteador liberados | Abrir `zettiadesk.exe` em PC fora da rede local ou instalar `zettiadesk.deb` no Linux | App abre sem UAC, exibe ID, nome **ZettiaDesk** e status `"Pronto"` em até 5s |
| **QA-02** | Sessão P2P Direta e E2E | Dois PCs em redes diferentes com NAT compatível | Inserir ID do PC B no PC A e digitar senha temporária | Conexão estabelecida; tráfego de vídeo criptografado E2E flui direto entre PC A e PC B |
| **QA-03** | Segurança de Chave (`-k _`) | Cliente sem a chave pública correta tentando parear | Tentar registrar ou conectar | Servidor recusa conexão por incompatibilidade de chave (`Key mismatch`) |
| **QA-04** | Contingência E2E sob CGNAT/NAT Simétrico | Pares atrás de NAT Simétrico + `zettiadesk-hbbr` (`21117/TCP`) ativo | Conectar entre dois PCs em NAT Simétrico | Sessão estabelecida via fallback `hbbr` mantendo criptografia E2E |
| **QA-05** | Persistência após Reboot | Servidor Linux reiniciado (`Linger=yes`) | Executar `podman ps` após boot | `zettiadesk-hbbs` e `zettiadesk-hbbr` sobem automaticamente sem conflitos |
| **QA-06** | Compatibilidade Zettia ERP | Central migrada para `ESQUEMA[3]` | Testar `/saude`, `/ativacoes`, `/licencas/revalidar` e `/painel` | 100% compatível, nenhuma conta ou licença ERP afetada |
| **QA-07** | Limite de Canais (Opção B) | Licença Profissional (5 canais) ou Gratuito (1 canal) ativa | Abrir sessões simultâneas até exceder o limite | `429 LIMIT_REACHED` e modal de upgrade exibido; ao fechar uma aba ou expirar TTL, libera slot |
| **QA-08** | Apoio PIX R$ 8+ e Meta VPS | App/Portal conectados à API | Alterar valor no modal PIX para R$ 8,00 / R$ 50,00 / R$ 100,00 | QR Code e Copia e Cola válidos e aceitos pelo app bancário; confirmação no painel atualiza meta R$ 3.000,00 |
| **QA-09** | Resiliência Offline da API | API inacessível ou timeout > 4s | Iniciar conexão remota | App não trava atendimento emergencial e degrada graciosamente |
| **QA-10** | Cancelamento 7 Dias (CDC) e LGPD | Nova assinatura criada há ≤ 7 dias vs > 7 dias | Acionar cancelamento dentro e fora da janela | Dentro de 7 dias cancela grátis e revoga dispositivos; após 7 dias informa fidelidade de 12 meses |
| **QA-11** | CRUD Clientes/Produtos com Trava Histórica | Cliente ou produto com vínculo vs sem vínculo | Tentar excluir ambos | Com histórico bloqueia exclusão e oferece Inativar; sem histórico exclui definitivamente |
| **QA-12** | Faturas, Baixa Renovação e Carência 5d | Assinatura ativa com fatura aberta | Gerar lote 2x, pagar fatura, testar carência e `/v1/cliente/*` | Lote idempotente; baixa renova `valida_ate`; carência 5d exibe aviso PIX no app; cross-tenant bloqueado |
| **QA-13** | Android APK Direto (`direct`) | `zettiadesk.apk` (`arm64-v8a`) instalado | Abrir app, acionar Controle de Entrada e conectar via PC | Exibe Prominent Disclosure PT-BR antes da Acessibilidade; oculta config manual de servidor; mantém Licença/PIX |
| **QA-14** | Android Play (`play` `.aab`) | `zettiadesk-play.aab` assinado com Keystore fixa | Revisar UI mobile e submeter no Play Console | `kZettiaPlayStoreFlavor=true` (zero botões/modais de doação ou pagamento PIX externo); ativação corporativa CNPJ ok |
