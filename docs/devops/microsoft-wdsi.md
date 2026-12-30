# Guia de Envio de Falso Positivo — Microsoft WDSI (`zettiadesk.exe`)

Envie o executável consolidado **uma única vez** após a conclusão do **build `#29`** e sincronização em `web\downloads\`.

## 1. Conferir o arquivo local e o hash SHA-256
No PowerShell, na raiz do projeto:

```powershell
Get-FileHash -Algorithm SHA256 "c:\opt\Onedrive\projetos\zettiadesk\web\downloads\zettiadesk.exe"
Get-Content "c:\opt\Onedrive\projetos\zettiadesk\web\downloads\SHA256SUMS.txt"
```

Confirme que o hash retornado por `Get-FileHash` é idêntico ao de `zettiadesk.exe` em `SHA256SUMS.txt`.

## 2. Preencher o formulário oficial Microsoft WDSI
1. Acesse **`https://www.microsoft.com/en-us/wdsi/filesubmission`**.
2. Clique em **Software developer** (Desenvolvedor de software) e faça login com sua conta Microsoft.
3. Em **Product**, selecione **Microsoft Defender Antivirus** (e, se disponível na tela seguinte ou em segundo envio, **Microsoft Defender SmartScreen**).
4. Em **File**, anexe:
   `c:\opt\Onedrive\projetos\zettiadesk\web\downloads\zettiadesk.exe`
5. Em **What do you believe this file is?**, marque:
   **Incorrectly detected as malware/PUA** (ou **Not malicious** / falso positivo).
6. Em **Detection name**, informe exatamente o nome exibido pelo Defender/SmartScreen (ou `Microsoft Defender SmartScreen / Unrecognized app` se for apenas o aviso azul de reputação).
7. Em **Additional information**, cole o texto abaixo (em inglês, substituindo `<HASH_SHA256>` pelo hash conferido no passo 1):

```text
ZettiaDesk is a legitimate commercial/open-source P2P remote support desktop application built from the official RustDesk 1.5.5 source code under GNU AGPL-3.0 (modified by Zettia for dedicated signaling, E2E encryption and licensing).

Official website: https://desk.zettia.com.br/
Public source code (AGPL-3.0): https://github.com/careduvie/zettiadesk
Official release SHA-256 manifest: https://desk.zettia.com.br/downloads/SHA256SUMS.txt
Submitted file SHA-256: <HASH_SHA256>

This executable is built transparently via GitHub Actions CI, uses end-to-end Curve25519/NaCl encryption, contains no telemetry or unwanted software, and requires explicit user consent before any remote session. Please review and classify this file as clean / safe to reduce false-positive Defender and SmartScreen warnings.
```

8. Envie o formulário e guarde o **Submission ID** retornado para acompanhar a análise no portal WDSI (geralmente 24h a 72h úteis).
