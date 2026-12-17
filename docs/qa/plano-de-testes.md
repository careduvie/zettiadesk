# Plano de Testes e Homologação — ZettiaDesk MVP

## 1. Testes Automatizados Locais (Customizador White-Label)
- **Comando:** `python -m unittest discover -s client-customizer/tests -v`
- **Cobertura:**
  - Configuração pura via `option_env!()` (`ZETTIA_RENDEZVOUS_SERVER` e `ZETTIA_RS_PUB_KEY`) e `APP_NAME` em `libs/hbb_common/src/config.rs`, sem expor hosts ou chaves no código-fonte.
  - Suporte ao modo padrão P2P prioritário com fallback `hbbr` E2E (e flag opcional `--strict-no-relay` em `src/client.rs`).
  - Paleta Zettia (`#10b981`) em `flutter/lib/common.dart`.
  - Simplificação da UI (`desktop_tab_page.dart`, `desktop_home_page.dart`, `connection_page.dart`).
  - Idempotência (reaplicação não duplica alterações) e detecção de quebra de âncora.

## 2. Matriz de Homologação em Produção (End-to-End)

| ID | Cenário | Pré-condição | Ação | Resultado Esperado |
| :--- | :--- | :--- | :--- | :--- |
| **QA-01** | Registro sem configuração | `zettiadesk-hbbs` ativo + firewall/roteador liberados | Abrir `zettiadesk.exe` em PC fora da rede local ou instalar `zettiadesk.deb` no Linux | App abre sem UAC, exibe ID, nome **ZettiaDesk** e status `"Pronto"` em até 5s |
| **QA-02** | Sessão P2P Direta e E2E | Dois PCs em redes diferentes com NAT compatível | Inserir ID do PC B no PC A e digitar senha temporária | Conexão estabelecida; tráfego de vídeo criptografado E2E flui direto entre PC A e PC B |
| **QA-03** | Segurança de Chave (`-k _`) | Cliente sem a chave pública correta tentando parear | Tentar registrar ou conectar | Servidor recusa conexão por incompatibilidade de chave (`Key mismatch`) |
| **QA-04** | Contingência E2E sob CGNAT/NAT Simétrico | Pares atrás de NAT Simétrico + `zettiadesk-hbbr` (`21117/TCP`) ativo | Conectar entre dois PCs em NAT Simétrico | Sessão estabelecida via fallback `hbbr` mantendo criptografia E2E |
| **QA-05** | Persistência após Reboot | Servidor Linux reiniciado (`Linger=yes`) | Executar `podman ps` após boot | `zettiadesk-hbbs` e `zettiadesk-hbbr` sobem automaticamente junto aos demais containers sem conflitos |
