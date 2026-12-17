# Plano de Testes e Homologação — ZettiaDesk MVP

## 1. Testes Automatizados Locais (Customizador White-Label)
- **Comando:** `python -m unittest discover -s client-customizer/tests -v`
- **Cobertura:**
  - Configuração pura via `option_env!()` (`ZETTIA_RENDEZVOUS_SERVER` e `ZETTIA_RS_PUB_KEY`) e `APP_NAME` em `libs/hbb_common/src/config.rs`, sem expor hosts ou chaves no código-fonte.
  - Bloqueio imediato de fallback para relay (`request_relay`) em `src/client.rs`.
  - Paleta Zettia (`#10b981`) em `flutter/lib/common.dart`.
  - Simplificação da UI (`desktop_tab_page.dart`, `desktop_home_page.dart`, `connection_page.dart`).
  - Idempotência (reaplicação não duplica alterações) e detecção de quebra de âncora.

## 2. Matriz de Homologação em Produção (End-to-End)

| ID | Cenário | Pré-condição | Ação | Resultado Esperado |
| :--- | :--- | :--- | :--- | :--- |
| **QA-01** | Registro sem configuração | `zettiadesk-hbbs` ativo + firewall/roteador liberados | Abrir `ZettiaDesk-Portable-x64.exe` em PC fora da rede local | App abre sem UAC, exibe ID e status `"Pronto"` em até 5s |
| **QA-02** | Sessão P2P Direta e E2E | Dois PCs em redes diferentes com NAT compatível | Inserir ID do PC B no PC A e digitar senha temporária | Conexão estabelecida; tráfego de vídeo criptografado E2E flui direto entre PC A e PC B |
| **QA-03** | Segurança de Chave (`-k _`) | Cliente sem a chave pública correta tentando parear | Tentar registrar ou conectar | Servidor recusa conexão por incompatibilidade de chave (`Key mismatch`) |
| **QA-04** | Bloqueio estrito CGNAT/Firewall | Pares atrás de NAT Simétrico incompatível | Tentar conectar | App aborta fallback imediatamente e exibe mensagem amigável PT-BR sem timeout na porta `21117` |
| **QA-05** | Persistência após Reboot | Servidor Linux reiniciado (`Linger=yes`) | Executar `podman ps` após boot | `zettiadesk-hbbs` sobe automaticamente junto aos demais containers sem conflitos |
