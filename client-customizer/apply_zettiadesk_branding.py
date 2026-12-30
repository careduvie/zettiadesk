"""Aplica identidade visual, configuração P2P/E2E e empacotamento ZettiaDesk no RustDesk 1.5.5."""

from __future__ import annotations

import argparse
import logging
import os
import re
import shutil
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_APP_NAME = "ZettiaDesk"
ZETTIA_BRAND_MARKER = "// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0"
ZETTIA_HASH_MARKER = "# [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("zettiadesk.branding")


class BrandingError(RuntimeError):
    """Erro lançado quando alguma âncora esperada no código upstream não é encontrada."""


def _read_text(path: Path) -> str:
    if not path.is_file():
        raise BrandingError(f"Arquivo esperado não encontrado: {path}")
    return path.read_text(encoding="utf-8")


def _write_text(path: Path, content: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if executable:
        try:
            os.chmod(path, 0o755)
        except OSError:
            pass


def _replace_once(content: str, pattern: str, replacement: str, label: str, flags: int = 0) -> str:
    if ZETTIA_BRAND_MARKER in replacement and replacement.strip() in content:
        return content
    if ZETTIA_HASH_MARKER in replacement and replacement.strip() in content:
        return content
    new_content, count = re.subn(pattern, replacement, content, count=1, flags=flags)
    if count != 1:
        raise BrandingError(f"Âncora '{label}' não encontrada ou ambígua (ocorrências={count}).")
    return new_content


def _extract_pngs_from_ico(ico_path: Path) -> dict[int, bytes]:
    """Extrai os quadros PNG embutidos em um arquivo .ico multi-resolução."""
    data = ico_path.read_bytes()
    if len(data) < 6:
        raise BrandingError(f"Arquivo .ico inválido ou truncado: {ico_path}")
    _reserved, ico_type, count = struct.unpack_from("<HHH", data, 0)
    if ico_type != 1 or count == 0:
        raise BrandingError(f"Cabeçalho .ico inválido em {ico_path}")

    png_sig = b"\x89PNG\r\n\x1a\n"
    frames: dict[int, bytes] = {}
    for index in range(count):
        entry_offset = 6 + (16 * index)
        if entry_offset + 16 > len(data):
            raise BrandingError(f"Entrada {index} truncada em {ico_path}")
        w_byte, _h_byte, _colors, _res, _planes, _bpp, size, offset = struct.unpack_from(
            "<BBBBHHII", data, entry_offset
        )
        width = 256 if w_byte == 0 else w_byte
        payload = data[offset : offset + size]
        if len(payload) != size or not payload.startswith(png_sig):
            raise BrandingError(f"Quadro {width}px não contém payload PNG válido em {ico_path}")
        frames[width] = payload
    return frames


def patch_hbb_config(config_path: Path, app_name: str) -> None:
    """Configura leitura por option_env!() do servidor hbbs, chave Ed25519 e nome do app sem expor segredos no código."""
    content = _read_text(config_path)

    if ZETTIA_BRAND_MARKER in content:
        logger.info("config.rs já customizado (idempotente).")
        return

    content = _replace_once(
        content,
        r'pub static ref PROD_RENDEZVOUS_SERVER: RwLock<String> = RwLock::new\("".to_owned\(\)\);',
        (
            f'{ZETTIA_BRAND_MARKER}\n'
            '    pub static ref PROD_RENDEZVOUS_SERVER: RwLock<String> = RwLock::new(\n'
            '        option_env!("ZETTIA_RENDEZVOUS_SERVER").unwrap_or("").to_owned()\n'
            '    );'
        ),
        "PROD_RENDEZVOUS_SERVER",
    )

    content = _replace_once(
        content,
        r'pub static ref APP_NAME: RwLock<String> = RwLock::new\("RustDesk".to_owned\(\)\);',
        f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{app_name}".to_owned());',
        "APP_NAME",
    )

    content = _replace_once(
        content,
        r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\["rs-ny\.rustdesk\.com"\];',
        (
            'pub const RENDEZVOUS_SERVERS: &[&str] = &[match option_env!("ZETTIA_RENDEZVOUS_SERVER") {\n'
            '    Some(s) if !s.is_empty() => s,\n'
            '    _ => "",\n'
            '}];'
        ),
        "RENDEZVOUS_SERVERS",
    )

    content = _replace_once(
        content,
        r'pub const RS_PUB_KEY: &str = "[^"]+";',
        (
            'pub const RS_PUB_KEY: &str = match option_env!("ZETTIA_RS_PUB_KEY") {\n'
            '    Some(k) if !k.is_empty() => k,\n'
            '    _ => "",\n'
            '};'
        ),
        "RS_PUB_KEY",
    )

    content = _replace_once(
        content,
        r"(pub fn get_rendezvous_server\(\) -> String \{\s*\n)",
        (
            r"\1"
            "        let custom = Config::get_option(\"custom-rendezvous-server\");\n"
            "        let custom_host = custom.split(':').next().unwrap_or(\"\").trim().to_ascii_lowercase();\n"
            "        if !custom.is_empty() && custom_host.ends_with(\".zettia.com.br\") {\n"
            "            let mut s = custom;\n"
            "            if !s.contains(':') {\n"
            "                s = format!(\"{s}:{RENDEZVOUS_PORT}\");\n"
            "            }\n"
            "            return s;\n"
            "        }\n"
            "        let mut forced = PROD_RENDEZVOUS_SERVER.read().unwrap().clone();\n"
            "        if !forced.is_empty() {\n"
            "            if !forced.contains(':') {\n"
            "                forced = format!(\"{forced}:{RENDEZVOUS_PORT}\");\n"
            "            }\n"
            "            return forced;\n"
            "        }\n"
        ),
        "get_rendezvous_server",
    )

    content = _replace_once(
        content,
        r"(pub fn get_rendezvous_servers\(\) -> Vec<String> \{\s*\n)",
        (
            r"\1"
            "        let custom = Config::get_option(\"custom-rendezvous-server\");\n"
            "        let custom_host = custom.split(':').next().unwrap_or(\"\").trim().to_ascii_lowercase();\n"
            "        if !custom.is_empty() && custom_host.ends_with(\".zettia.com.br\") {\n"
            "            return vec![custom];\n"
            "        }\n"
            "        let forced = PROD_RENDEZVOUS_SERVER.read().unwrap().clone();\n"
            "        if !forced.is_empty() {\n"
            "            return vec![forced];\n"
            "        }\n"
        ),
        "get_rendezvous_servers",
    )

    _write_text(config_path, content)
    logger.info("config.rs atualizado com injeção por option_env!() e branding '%s'.", app_name)


def patch_disable_upstream_update_check(common_rs_path: Path) -> None:
    """Neutraliza defensivamente do_check_software_update() para nunca consultar api.rustdesk.com."""
    if not common_rs_path.is_file():
        return
    content = _read_text(common_rs_path)
    if ZETTIA_BRAND_MARKER in content:
        logger.info("src/common.rs já possui bloqueio defensivo de update upstream (idempotente).")
        return
    content = _replace_once(
        content,
        r"(pub async fn do_check_software_update\(\) -> hbb_common::ResultType<\(\)> \{\s*\n)",
        (
            r"\1"
            f"    {ZETTIA_BRAND_MARKER}\n"
            "    if !crate::get_app_name().is_empty() {\n"
            "        return Ok(());\n"
            "    }\n"
        ),
        "CommonRs.disableUpstreamUpdateCheck",
    )
    _write_text(common_rs_path, content)
    logger.info("src/common.rs atualizado: do_check_software_update() neutralizado defensivamente.")


def patch_hbb_log_basename(lib_rs_path: Path, app_name: str) -> None:
    """Força flexi_logger a usar basename zettiadesk (em vez de rustdesk) nos arquivos .log em todas as plataformas."""
    if not lib_rs_path.is_file():
        return
    content = _read_text(lib_rs_path)
    if ZETTIA_BRAND_MARKER in content:
        logger.info("libs/hbb_common/src/lib.rs já possui basename de log customizado (idempotente).")
        return
    content = _replace_once(
        content,
        r"\.log_to_file\(FileSpec::default\(\)\.directory\(path\)\)",
        (
            f"{ZETTIA_BRAND_MARKER}\n"
            "                    .log_to_file(FileSpec::default().directory(path).basename(config::APP_NAME.read().unwrap().to_lowercase()))"
        ),
        "HbbCommonLib.log_basename",
    )
    _write_text(lib_rs_path, content)
    logger.info("Basename de arquivos de log alterado para '%s' em libs/hbb_common/src/lib.rs.", app_name.lower())


def patch_hbb_websocket(websocket_rs_path: Path) -> None:
    """Força WSS (HTTPS porta 443) em check_ws para domínios sem depender de api-server."""
    if not websocket_rs_path.is_file():
        return
    content = _read_text(websocket_rs_path)
    if ZETTIA_BRAND_MARKER in content:
        logger.info("libs/hbb_common/src/websocket.rs já força WSS em domínios (idempotente).")
        return
    content = _replace_once(
        content,
        r'let\s+protocol\s*=\s*if\s+is_domain\s*\{\s*'
        r'let\s+api_server\s*=\s*Config::get_option\("api-server"\);\s*'
        r'if\s+api_server\.starts_with\("https"\)\s*\{\s*"wss"\s*\}\s*else\s*\{\s*"ws"\s*\}\s*'
        r'\}\s*else\s*\{\s*"ws"\s*\};',
        f'{ZETTIA_BRAND_MARKER}\n    let protocol = if is_domain {{ "wss" }} else {{ "ws" }};',
        "HbbWebsocket.forceWss",
    )
    _write_text(websocket_rs_path, content)
    logger.info("libs/hbb_common/src/websocket.rs atualizado para forçar WSS (porta 443) em domínios.")


def patch_client_no_relay(client_path: Path) -> None:
    """Modo estrito opcional: bloqueia fallback para relay (hbbr :21117) retornando mensagem PT-BR."""
    content = _read_text(client_path)

    if ZETTIA_BRAND_MARKER in content:
        logger.info("src/client.rs já possui bloqueio P2P puro (idempotente).")
        return

    anchor = (
        r"(async fn request_relay\([^)]*\)\s*->\s*ResultType<Stream>\s*\{\s*\n)"
    )
    injection = (
        r"\1"
        f"        {ZETTIA_BRAND_MARKER}\n"
        '        hbb_common::bail!("Não foi possível estabelecer conexão direta (P2P) com o computador parceiro devido a bloqueio estrito de Firewall ou CGNAT. Nenhum dado foi enviado a servidores intermediários.");\n'
    )
    content = _replace_once(content, anchor, injection, "request_relay", flags=re.DOTALL)
    _write_text(client_path, content)
    logger.info("src/client.rs atualizado: fallback para relay desativado (modo estrito).")


def patch_flutter_theme(common_dart_path: Path) -> None:
    """Aplica a paleta oficial Emerald/Slate da Zettia em flutter/lib/common.dart."""
    content = _read_text(common_dart_path)

    if ZETTIA_BRAND_MARKER in content:
        logger.info("flutter/lib/common.dart já possui tema Zettia (idempotente).")
        return

    replacements = [
        (r"static const Color accent = Color\(0xFF0071FF\);", f"{ZETTIA_BRAND_MARKER}\n  static const Color accent = Color(0xFF059669);", "MyTheme.accent"),
        (r"static const Color accent50 = Color\(0x770071FF\);", "static const Color accent50 = Color(0x77059669);", "MyTheme.accent50"),
        (r"static const Color accent80 = Color\(0xAA0071FF\);", "static const Color accent80 = Color(0xAA059669);", "MyTheme.accent80"),
        (r"static const Color idColor = Color\(0xFF00B6F0\);", "static const Color idColor = Color(0xFF059669);", "MyTheme.idColor"),
        (r"static const Color button = Color\(0xFF2C8CFF\);", "static const Color button = Color(0xFF059669);", "MyTheme.button"),
    ]
    for pattern, repl, label in replacements:
        content = _replace_once(content, pattern, repl, label)

    _write_text(common_dart_path, content)
    logger.info("Paleta de cores Zettia (#059669) aplicada em flutter/lib/common.dart.")


def _insert_import_once(content: str, import_line: str) -> str:
    if import_line in content:
        return content
    lines = content.splitlines(keepends=True)
    last_import_idx = -1
    for i, line in enumerate(lines):
        if line.lstrip().startswith("import "):
            last_import_idx = i
    if last_import_idx >= 0:
        lines.insert(last_import_idx + 1, f"{import_line}\n")
        return "".join(lines)
    return f"{import_line}\n{content}"


def install_zettiadesk_flutter_module(
    rustdesk_dir: Path,
    license_api_url: str,
    play_store_flavor: bool = False,
    app_version: str = "1.5.5",
    build_number: int = 0,
) -> None:
    """Copia o módulo auxiliar aberto flutter/lib/zettiadesk/ e injeta ZETTIA_LICENSE_API_URL, versão e flavor."""
    templates_dir = Path(__file__).resolve().parent / "flutter_templates"
    if not templates_dir.is_dir():
        raise BrandingError(f"Diretório de templates Flutter não encontrado: {templates_dir}")

    target_dir = rustdesk_dir / "flutter/lib/zettiadesk"
    target_dir.mkdir(parents=True, exist_ok=True)

    url_limpa = license_api_url.strip().rstrip("/")
    versao_limpa = app_version.strip() or "1.5.5"
    config_tpl = _read_text(templates_dir / "zettia_build_config.dart.tpl")
    config_out = (
        config_tpl.replace("__ZETTIA_LICENSE_API_URL__", url_limpa)
        .replace("__ZETTIA_PLAY_STORE_FLAVOR__", "true" if play_store_flavor else "false")
        .replace("__ZETTIA_APP_VERSION__", versao_limpa)
        .replace("__ZETTIA_BUILD_NUMBER__", str(max(0, int(build_number))))
    )
    _write_text(target_dir / "zettia_build_config.dart", config_out)

    for dart_file in ("zettia_storage.dart", "zettia_license_service.dart", "zettia_updater.dart", "zettia_widgets.dart"):
        src = templates_dir / dart_file
        _write_text(target_dir / dart_file, _read_text(src))

    logger.info(
        "Módulo flutter/lib/zettiadesk/ instalado (API=%s, flavor=%s).",
        "build" if url_limpa else "self-hosted",
        "play" if play_store_flavor else "direct",
    )


def patch_flutter_session_hooks(rustdesk_dir: Path) -> None:
    """Integra hooks de limite de canais simultâneos (common.dart) e encerramento (remote_tab_page.dart)."""
    common_dart = rustdesk_dir / "flutter/lib/common.dart"
    common_content = _read_text(common_dart)
    hook_marker = "ZettiaLicenseService.instance.beforeConnect"
    if hook_marker not in common_content:
        common_content = _insert_import_once(
            common_content,
            "import 'package:flutter_hbb/zettiadesk/zettia_license_service.dart';",
        )
        common_content = _replace_once(
            common_content,
            r"(  id = id\.replaceAll\(' ', ''\);\s*\n)",
            (
                r"\1"
                "  if ((isAndroid || (isDesktop && desktopType == DesktopType.main)) && !isFileTransfer && !isTcpTunneling) {\n"
                "    final zettiaAllowed = await ZettiaLicenseService.instance.beforeConnect(context, id);\n"
                "    if (!zettiaAllowed) return;\n"
                "  }\n"
            ),
            "CommonDart.connectBeforeHook",
        )
        _write_text(common_dart, common_content)
        logger.info("Hook de cota de conexões/recentes aplicado em flutter/lib/common.dart.")

    remote_tab = rustdesk_dir / "flutter/lib/desktop/pages/remote_tab_page.dart"
    if remote_tab.is_file():
        rtab_content = _read_text(remote_tab)
        if "ZettiaLicenseService.instance.notifySessionClosedFromRemoteWindow" not in rtab_content:
            rtab_content = _insert_import_once(
                rtab_content,
                "import 'package:flutter_hbb/zettiadesk/zettia_license_service.dart';",
            )
            rtab_content = _replace_once(
                rtab_content,
                r"(void onRemoveId\(String id\) async \{\s*\n)",
                (
                    r"\1"
                    f"    {ZETTIA_BRAND_MARKER}\n"
                    "    ZettiaLicenseService.instance.notifySessionClosedFromRemoteWindow(id);\n"
                ),
                "RemoteTabPage.onRemoveId",
            )
            _write_text(remote_tab, rtab_content)
            logger.info("Hook de encerramento de sessão aplicado em remote_tab_page.dart.")

    mobile_remote = rustdesk_dir / "flutter/lib/mobile/pages/remote_page.dart"
    if mobile_remote.is_file():
        mrem_content = _read_text(mobile_remote)
        if "ZettiaLicenseService.instance.encerrarSessaoImediata" not in mrem_content:
            mrem_content = _insert_import_once(
                mrem_content,
                "import 'package:flutter_hbb/zettiadesk/zettia_license_service.dart';",
            )
            mrem_content = _replace_once(
                mrem_content,
                r"(    removeSharedStates\(widget\.id\);\s*\n)",
                (
                    r"\1"
                    f"    {ZETTIA_BRAND_MARKER}\n"
                    "    unawaited(ZettiaLicenseService.instance.encerrarSessaoImediata(widget.id));\n"
                ),
                "MobileRemotePage.dispose",
            )
            _write_text(mobile_remote, mrem_content)
            logger.info("Hook de encerramento imediato de sessão aplicado em mobile/pages/remote_page.dart.")


def patch_flutter_ui(
    tab_page_path: Path,
    home_page_path: Path,
    connection_page_path: Path,
    app_name: str,
) -> None:
    """Simplifica a interface desktop com UX/UI profissional: Recentes, Plano, Apoio PIX e Sobre AGPL-3.0."""
    tab_content = _read_text(tab_page_path)
    if ZETTIA_BRAND_MARKER not in tab_content:
        tab_content = _replace_once(
            tab_content,
            r"offstage:\s*bind\.isIncomingOnly\(\)\s*\|\|\s*bind\.isDisableSettings\(\),",
            f"{ZETTIA_BRAND_MARKER}\n                offstage: true,",
            "DesktopTabPage.settingsOffstage",
        )
        _write_text(tab_page_path, tab_content)
        logger.info("Botão de configurações ocultado em desktop_tab_page.dart.")

    home_content = _read_text(home_page_path)
    if ZETTIA_BRAND_MARKER not in home_content:
        home_content = _insert_import_once(
            home_content,
            "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
        )
        home_content = _replace_once(
            home_content,
            r"child:\s*loadPowered\(context\),",
            (
                "child: Padding(\n"
                "            padding: const EdgeInsets.only(top: 12, bottom: 2),\n"
                "            child: InkWell(\n"
                "              onTap: () => launchUrl(Uri.parse('https://desk.zettia.com.br')),\n"
                "              child: Text(\n"
                f"                '{app_name} • by Zettia',\n"
                "                style: TextStyle(\n"
                "                  fontSize: 12,\n"
                "                  fontWeight: FontWeight.w600,\n"
                "                  color: ZettiaPalette.of(context).accentText,\n"
                "                ),\n"
                "              ),\n"
                "            ),\n"
                "          ),"
            ),
            "DesktopHomePage.loadPowered",
        )
        about_footer = (
            "Expanded(child: Container()),\n"
            "                Padding(\n"
            "                  padding: const EdgeInsets.only(bottom: 6, left: 6, right: 6),\n"
            "                  child: Wrap(\n"
            "                    alignment: WrapAlignment.center,\n"
            "                    crossAxisAlignment: WrapCrossAlignment.center,\n"
            "                    spacing: 4,\n"
            "                    runSpacing: 2,\n"
            "                    children: [\n"
            "                      const ZettiaLicenseFooterButton(),\n"
            "                      const ZettiaSupportFooterButton(),\n"
            "                      InkWell(\n"
            "                        borderRadius: BorderRadius.circular(8),\n"
            "                        onTap: () {\n"
            "                          showDialog<void>(\n"
            "                            context: context,\n"
            "                            builder: (ctx) => AlertDialog(\n"
            f"                              title: const Text('Sobre o {app_name}'),\n"
            "                              content: const SingleChildScrollView(\n"
            "                                child: Column(\n"
            "                                  mainAxisSize: MainAxisSize.min,\n"
            "                                  crossAxisAlignment: CrossAxisAlignment.start,\n"
            "                                  children: [\n"
            f"                                    Text('{app_name} • Acesso Remoto P2P Criptografado', style: TextStyle(fontWeight: FontWeight.w600)),\n"
            "                                    SizedBox(height: 8),\n"
            "                                    Text('Mantido pela Zettia (desk.zettia.com.br). Conexão direta Peer-to-Peer com criptografia ponta a ponta (Curve25519 / NaCl).'),\n"
            "                                    SizedBox(height: 8),\n"
            "                                    Text('Idealizado e mantido por Carlos Eduardo Inácio Vieira (Zettia) em co-criação de engenharia com Antigravity (Google DeepMind).'),\n"
            "                                    SizedBox(height: 10),\n"
            "                                    Text('LGPD & Responsabilidade de Uso', style: TextStyle(fontWeight: FontWeight.w600)),\n"
            "                                    SizedBox(height: 4),\n"
            "                                    Text('Eventuais gravações de atendimento ficam sempre sob controle e armazenamento próprio do cliente (nunca nos servidores Zettia). Qualquer uso indevido, cópia ou exclusão de arquivos é de exclusiva responsabilidade do usuário ou empresa.'),\n"
            "                                    SizedBox(height: 12),\n"
            "                                    Text('Software Livre & Atribuição (GNU AGPL-3.0)', style: TextStyle(fontWeight: FontWeight.w600)),\n"
            "                                    SizedBox(height: 6),\n"
            f"                                    Text('O {app_name} é derivado do projeto de código aberto RustDesk (Copyright © Purslane Tech Pte. Ltd. e contribuidores), licenciado sob a GNU Affero General Public License v3.0 (AGPL-3.0). Não há afiliação oficial ou endosso da marca RustDesk.'),\n"
            "                                  ],\n"
            "                                ),\n"
            "                              ),\n"
            "                              actions: [\n"
            "                                TextButton(\n"
            "                                  onPressed: () => launchUrl(Uri.parse('https://desk.zettia.com.br/termos.html')),\n"
            "                                  child: const Text('Termos & LGPD'),\n"
            "                                ),\n"
            "                                TextButton(\n"
            "                                  onPressed: () => launchUrl(Uri.parse('https://github.com/careduvie/zettiadesk')),\n"
            "                                  child: const Text('Código-Fonte (GitHub)'),\n"
            "                                ),\n"
            "                                TextButton(\n"
            "                                  onPressed: () => launchUrl(Uri.parse('https://desk.zettia.com.br/LICENSE-AGPL-3.0.txt')),\n"
            "                                  child: const Text('Licença AGPL-3.0'),\n"
            "                                ),\n"
            "                                TextButton(\n"
            "                                  onPressed: () => Navigator.of(ctx).pop(),\n"
            "                                  child: const Text('Fechar'),\n"
            "                                ),\n"
            "                              ],\n"
            "                            ),\n"
            "                          );\n"
            "                        },\n"
            "                        child: Padding(\n"
            "                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),\n"
            "                          child: Row(\n"
            "                            mainAxisSize: MainAxisSize.min,\n"
            "                            children: [\n"
            "                              Icon(Icons.info_outline, size: 15, color: ZettiaPalette.of(context).textMuted),\n"
            "                              const SizedBox(width: 5),\n"
            f"                              Text('Sobre', style: TextStyle(fontSize: 12, color: ZettiaPalette.of(context).textMuted)),\n"
            "                            ],\n"
            "                          ),\n"
            "                        ),\n"
            "                      ),\n"
            "                    ],\n"
            "                  ),\n"
            "                ),"
        )
        home_content = _replace_once(
            home_content,
            r"Expanded\(child:\s*Container\(\)\),?",
            about_footer,
            "DesktopHomePage.aboutFooter",
        )
        home_content = _replace_once(
            home_content,
            r"(Widget buildPopupMenu\(BuildContext context\) \{\s*\n)",
            f"\\1    {ZETTIA_BRAND_MARKER}\n    return const SizedBox.shrink();\n",
            "DesktopHomePage.buildPopupMenu",
        )
        home_content = _replace_once(
            home_content,
            r"(Widget buildHelpCards\(String updateUrl\) \{\s*\n)",
            (
                f"\\1    {ZETTIA_BRAND_MARKER}\n"
                "    if (isWindows && !bind.isDisableInstallation()) {\n"
                "      if (bind.mainIsInstalled() &&\n"
                "          !bind.isOutgoingOnly() &&\n"
                "          !mainGetBoolOptionSync(kOptionStopService) &&\n"
                "          !bind.mainIsInstalledDaemon(prompt: false)) {\n"
                "        return buildInstallCard('', 'install_daemon_tip', 'Install', () async {\n"
                "          await rustDeskWinManager.closeAllSubWindows();\n"
                "          await start_service(true);\n"
                "        });\n"
                "      }\n"
                "      if (!bind.mainIsInstalled()) {\n"
                "        return buildInstallCard(\n"
                "          '',\n"
                "          bind.isOutgoingOnly() ? '' : 'install_tip',\n"
                "          'Install',\n"
                "          () async {\n"
                "            await rustDeskWinManager.closeAllSubWindows();\n"
                "            bind.mainGotoInstall();\n"
                "          },\n"
                "        );\n"
                "      }\n"
                "      if (bind.mainIsInstalledLowerVersion()) {\n"
                "        return buildInstallCard(\n"
                "          'Atualização',\n"
                "          'Nova versão pronta para atualizar esta instalação.',\n"
                "          'Atualizar instalação',\n"
                "          () async {\n"
                "            await rustDeskWinManager.closeAllSubWindows();\n"
                "            bind.mainUpdateMe();\n"
                "          },\n"
                "        );\n"
                "      }\n"
                "    }\n"
                "    return const SizedBox.shrink();\n"
            ),
            "DesktopHomePage.buildHelpCards",
        )
        home_content = _replace_once(
            home_content,
            r"(_updateTimer\s*=\s*periodic_immediate\(const Duration\(seconds:\s*1\),\s*\(\)\s*async\s*\{\s*\n)",
            (
                "int zettiaLastVideoConnCount = 0;\n"
                r"    \1"
                "      try {\n"
                "        final zettiaConnRaw = jsonDecode(await bind.mainGetConnectStatus());\n"
                "        final zettiaCurrVideoConn = zettiaConnRaw is Map\n"
                "            ? (int.tryParse((zettiaConnRaw['video_conn_count'] ?? '0').toString()) ?? 0)\n"
                "            : 0;\n"
                "        if (zettiaLastVideoConnCount == 0 && zettiaCurrVideoConn > 0) {\n"
                "          unawaited(windowManager.minimize());\n"
                "        }\n"
                "        zettiaLastVideoConnCount = zettiaCurrVideoConn;\n"
                "      } catch (_) {}\n"
            ),
            "DesktopHomePage.autoMinimizeOnIncoming",
        )
        _write_text(home_page_path, home_content)
        logger.info("Marca ZettiaDesk, botão Apoiar projeto e diálogo Sobre (AGPL-3.0 + LGPD) aplicados em desktop_home_page.dart.")

    conn_content = _read_text(connection_page_path)
    if ZETTIA_BRAND_MARKER not in conn_content:
        conn_content = _insert_import_once(
            conn_content,
            "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
        )
        p2p_panel = (
            f"{ZETTIA_BRAND_MARKER}\n"
            "            Expanded(\n"
            "              child: ZettiaRecentPeersPanel(\n"
            "                onConnectPeer: (peerId) => connect(context, peerId),\n"
            "              ),\n"
            "            ),"
        )
        conn_content = _replace_once(
            conn_content,
            r"Expanded\(child:\s*PeerTabPage\(\)\),",
            p2p_panel,
            "ConnectionPage.PeerTabPage",
        )
        _write_text(connection_page_path, conn_content)
        logger.info("Painel ZettiaRecentPeersPanel aplicado em connection_page.dart.")


def patch_desktop_install_page(install_page_path: Path) -> None:
    """Troca link residual de privacidade/EULA da tela Instalar para desk.zettia.com.br/termos.html."""
    if not install_page_path.is_file():
        return
    content = _read_text(install_page_path)
    if ZETTIA_BRAND_MARKER in content:
        return
    content = _replace_once(
        content,
        r"launchUrlString\(\s*'https://rustdesk\.com/privacy\.html'\)",
        "launchUrlString('https://desk.zettia.com.br/termos.html')",
        "InstallPage.privacyUrl",
        flags=re.DOTALL,
    )
    content = _replace_once(
        content,
        r"message:\s*'https://rustdesk\.com/privacy\.html'",
        "message: 'https://desk.zettia.com.br/termos.html'",
        "InstallPage.privacyTooltip",
    )
    content = f"{ZETTIA_BRAND_MARKER}\n{content}"
    _write_text(install_page_path, content)
    logger.info("Link de termos/privacidade atualizado em desktop/pages/install_page.dart.")


def patch_desktop_setting_page(setting_page_path: Path) -> None:
    """Substitui a aba legada 'Account' (RustDesk Pro) pela tela nativa ZettiaAccountSettingsPage e links Zettia."""
    if not setting_page_path.is_file():
        return
    st_txt = _read_text(setting_page_path)
    if ZETTIA_BRAND_MARKER in st_txt:
        return
    st_txt = _insert_import_once(
        st_txt,
        "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
    )
    st_txt = _replace_once(
        st_txt,
        r"_TabInfo\(tab,\s*'Account',\s*Icons\.person_outline,\s*Icons\.person\)",
        "_TabInfo(tab, 'Licença', Icons.verified_user_outlined, Icons.verified_user)",
        "DesktopSettingPage.accountTabInfo",
    )
    st_txt = _replace_once(
        st_txt,
        r"children\.add\(const _Account\(\)\);",
        f"{ZETTIA_BRAND_MARKER}\n          children.add(const ZettiaAccountSettingsPage());",
        "DesktopSettingPage.accountTabBody",
    )
    if "launchUrlString('https://rustdesk.com/privacy.html');" in st_txt:
        st_txt = st_txt.replace(
            "launchUrlString('https://rustdesk.com/privacy.html');",
            "launchUrlString('https://desk.zettia.com.br/privacidade.html');",
        )
    if "launchUrlString('https://rustdesk.com');" in st_txt:
        st_txt = st_txt.replace(
            "launchUrlString('https://rustdesk.com');",
            "launchUrlString('https://desk.zettia.com.br');",
        )
    _write_text(setting_page_path, st_txt)
    logger.info("Aba 'Conta' substituída por 'Licença' e links atualizados em desktop_setting_page.dart.")


def patch_desktop_server_page(server_page_path: Path) -> None:
    """Minimiza automaticamente a janela CM para a barra de tarefas quando autorizada/conectada."""
    if not server_page_path.is_file():
        return
    sp_txt = _read_text(server_page_path)
    if ZETTIA_BRAND_MARKER in sp_txt:
        return
    sp_txt = _replace_once(
        sp_txt,
        r"(_timer\s*=\s*Timer\.periodic\(Duration\(seconds:\s*1\),\s*\(_\)\s*\{\s*\n\s*if\s*\(client\.authorized\s*&&\s*!client\.disconnected\)\s*\{\s*\n)",
        (
            f"    {ZETTIA_BRAND_MARKER}\n"
            "    bool zettiaCmMinimized = false;\n"
            r"    \1"
            "        if (!zettiaCmMinimized) {\n"
            "          zettiaCmMinimized = true;\n"
            "          windowManager.minimize();\n"
            "        }\n"
        ),
        "DesktopServerPage.autoMinimizeAuthorized",
    )
    _write_text(server_page_path, sp_txt)
    logger.info("Auto-minimização na barra de tarefas aplicada em desktop/pages/server_page.dart.")


def patch_windows_branding_and_icons(
    rustdesk_dir: Path,
    assets_dir: Path,
    app_name: str,
) -> None:
    """Atualiza nome do binário, metadados Win32, splash portátil e ícones PNG/ICO/SVG."""
    app_slug = app_name.lower()

    win_cmake = rustdesk_dir / "flutter/windows/CMakeLists.txt"
    win_cmake_content = _read_text(win_cmake)
    if ZETTIA_HASH_MARKER not in win_cmake_content:
        win_cmake_content = _replace_once(
            win_cmake_content,
            r"project\(rustdesk LANGUAGES CXX\)",
            f"{ZETTIA_HASH_MARKER}\nproject({app_slug} LANGUAGES CXX)",
            "WindowsCMake.project",
        )
        win_cmake_content = _replace_once(
            win_cmake_content,
            r'set\(BINARY_NAME "rustdesk"\)',
            f'set(BINARY_NAME "{app_slug}")',
            "WindowsCMake.BINARY_NAME",
        )
        _write_text(win_cmake, win_cmake_content)

    runner_rc = rustdesk_dir / "flutter/windows/runner/Runner.rc"
    runner_content = _read_text(runner_rc)
    if ZETTIA_BRAND_MARKER not in runner_content:
        runner_content = (
            runner_content.replace('"RustDesk Remote Desktop"', f'"{app_name} Acesso Remoto P2P"')
            .replace('"InternalName", "rustdesk"', f'"InternalName", "{app_slug}"')
            .replace('"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{app_slug}.exe"')
            .replace('"ProductName", "RustDesk"', f'"ProductName", "{app_name}"')
        )
        runner_content = f"{ZETTIA_BRAND_MARKER}\n{runner_content}"
        _write_text(runner_rc, runner_content)

    main_cpp = rustdesk_dir / "flutter/windows/runner/main.cpp"
    main_content = _read_text(main_cpp)
    if 'std::wstring app_name = L"RustDesk";' in main_content:
        main_content = main_content.replace(
            'std::wstring app_name = L"RustDesk";',
            f'std::wstring app_name = L"{app_name}";',
        )
        _write_text(main_cpp, main_content)

    portable_toml = rustdesk_dir / "libs/portable/Cargo.toml"
    toml_content = _read_text(portable_toml)
    toml_content = (
        toml_content.replace('description = "RustDesk Remote Desktop"', f'description = "{app_name} Acesso Remoto P2P"')
        .replace('ProductName = "RustDesk"', f'ProductName = "{app_name}"')
        .replace('OriginalFilename = "rustdesk.exe"', f'OriginalFilename = "{app_slug}.exe"')
        .replace('FileDescription = "RustDesk Remote Desktop"', f'FileDescription = "{app_name} Acesso Remoto P2P"')
    )
    _write_text(portable_toml, toml_content)

    portable_ui = rustdesk_dir / "libs/portable/src/ui.rs"
    ui_content = _read_text(portable_ui)
    if ZETTIA_BRAND_MARKER not in ui_content:
        ui_content = _replace_once(
            ui_content,
            r"const BG_COLOR: \[u8; 3\] = \[90, 90, 120\];",
            f"{ZETTIA_BRAND_MARKER}\nconst BG_COLOR: [u8; 3] = [15, 23, 42];",
            "PortableUI.BG_COLOR",
        )
        ui_content = _replace_once(
            ui_content,
            r"const BORDER_COLOR: \[u8; 3\] = \[40, 40, 40\];",
            "const BORDER_COLOR: [u8; 3] = [16, 185, 129];",
            "PortableUI.BORDER_COLOR",
        )
        _write_text(portable_ui, ui_content)

    portable_main = rustdesk_dir / "libs/portable/src/main.rs"
    if portable_main.is_file():
        pm_txt = _read_text(portable_main)
        if ZETTIA_BRAND_MARKER not in pm_txt:
            pm_txt = _replace_once(
                pm_txt,
                r'const APP_PREFIX: &str = "rustdesk";',
                f'{ZETTIA_BRAND_MARKER}\nconst APP_PREFIX: &str = "{app_slug}";',
                "PortableMain.APP_PREFIX",
            )
            pm_txt = _replace_once(
                pm_txt,
                r'const VERIFIED_UPDATE_FILE_PREFIX: &str = "rustdesk-verified-";',
                f'const VERIFIED_UPDATE_FILE_PREFIX: &str = "{app_slug}-verified-";',
                "PortableMain.VERIFIED_UPDATE_FILE_PREFIX",
            )
            pm_txt = _replace_once(
                pm_txt,
                r"cmd\.env\(APPNAME_RUNTIME_ENV_KEY,\s*exe_name\);",
                'cmd.env(APPNAME_RUNTIME_ENV_KEY, exe_name);\n    cmd.env("ZETTIA_PORTABLE_EXE", &exe);',
                "PortableMain.ZETTIA_PORTABLE_EXE",
            )
            _write_text(portable_main, pm_txt)
            logger.info("Prefixos de diretório e atualização do portátil alterados para '%s'.", app_slug)

    portable_label_src = assets_dir / "portable_label.png"
    portable_label_dst = rustdesk_dir / "libs/portable/src/res/label.png"
    if portable_label_src.is_file() and portable_label_dst.parent.is_dir():
        shutil.copy2(portable_label_src, portable_label_dst)

    ico_src = assets_dir / "app_icon.ico"
    svg_src = assets_dir / "icon.svg"
    if not ico_src.is_file():
        raise BrandingError(f"Ícone obrigatório não encontrado: {ico_src}")

    ico_targets = [
        rustdesk_dir / "res/icon.ico",
        rustdesk_dir / "res/tray-icon.ico",
        rustdesk_dir / "flutter/windows/runner/resources/app_icon.ico",
    ]
    for target in ico_targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ico_src, target)

    png_frames = _extract_pngs_from_ico(ico_src)
    res_dir = rustdesk_dir / "res"
    res_dir.mkdir(parents=True, exist_ok=True)
    png_targets = {
        res_dir / "32x32.png": png_frames.get(32) or png_frames[max(png_frames)],
        res_dir / "64x64.png": png_frames.get(64) or png_frames[max(png_frames)],
        res_dir / "128x128.png": png_frames.get(128) or png_frames[max(png_frames)],
        res_dir / "128x128@2x.png": png_frames.get(256) or png_frames[max(png_frames)],
        res_dir / "icon.png": png_frames.get(256) or png_frames[max(png_frames)],
        res_dir / "mac-icon.png": png_frames.get(256) or png_frames[max(png_frames)],
    }
    for png_path, png_bytes in png_targets.items():
        png_path.write_bytes(png_bytes)

    flutter_icon_png = rustdesk_dir / "flutter/assets/icon.png"
    if flutter_icon_png.is_file():
        flutter_icon_png.write_bytes(png_frames.get(256) or png_frames[max(png_frames)])

    if svg_src.is_file():
        svg_targets = [
            rustdesk_dir / "flutter/assets/icon.svg",
            rustdesk_dir / "res/icon.svg",
            rustdesk_dir / "res/scalable.svg",
        ]
        for target in svg_targets:
            if target.parent.is_dir():
                shutil.copy2(svg_src, target)

    logger.info("Metadados Win32, splash portátil e ícones PNG/ICO/SVG aplicados com sucesso.")


def patch_linux_branding_and_deb(
    rustdesk_dir: Path,
    app_name: str,
) -> None:
    """Atualiza binário, APPLICATION_ID, .desktop, systemd, scripts DEBIAN e build.py para zettiadesk.deb."""
    app_slug = app_name.lower()

    linux_cmake = rustdesk_dir / "flutter/linux/CMakeLists.txt"
    cmake_content = _read_text(linux_cmake)
    if ZETTIA_HASH_MARKER not in cmake_content:
        cmake_content = _replace_once(
            cmake_content,
            r'set\(BINARY_NAME "rustdesk"\)',
            f'{ZETTIA_HASH_MARKER}\nset(BINARY_NAME "{app_slug}")',
            "LinuxCMake.BINARY_NAME",
        )
        cmake_content = _replace_once(
            cmake_content,
            r'set\(APPLICATION_ID "com\.carriez\.flutter_hbb"\)',
            f'set(APPLICATION_ID "br.com.zettia.{app_slug}")',
            "LinuxCMake.APPLICATION_ID",
        )
        _write_text(linux_cmake, cmake_content)

    my_app = rustdesk_dir / "flutter/linux/my_application.cc"
    my_app_content = _read_text(my_app)
    if ZETTIA_BRAND_MARKER not in my_app_content:
        my_app_content = _replace_once(
            my_app_content,
            r'gtk_icon_theme_load_icon\(theme,\s*"rustdesk",',
            f'gtk_icon_theme_load_icon(theme, "{app_slug}",',
            "LinuxMyApp.icon_name",
        )
        my_app_content = _replace_once(
            my_app_content,
            r'gtk_header_bar_set_title\(header_bar,\s*"rustdesk"\);',
            f'{ZETTIA_BRAND_MARKER}\n    gtk_header_bar_set_title(header_bar, "{app_name}");',
            "LinuxMyApp.header_title",
        )
        my_app_content = _replace_once(
            my_app_content,
            r'gtk_window_set_title\(window,\s*"rustdesk"\);',
            f'gtk_window_set_title(window, "{app_name}");',
            "LinuxMyApp.window_title",
        )
        _write_text(my_app, my_app_content)

    drmtap_dl = rustdesk_dir / "libs/scrap/src/common/drmtap_dl.rs"
    drmtap_content = _read_text(drmtap_dl)
    if ZETTIA_BRAND_MARKER not in drmtap_content:
        drmtap_content = _replace_once(
            drmtap_content,
            r'const INSTALLED:\s*&str\s*=\s*"/usr/lib/rustdesk/libdrmtap\.so\.0";',
            f'{ZETTIA_BRAND_MARKER}\n        const INSTALLED: &str = "/usr/lib/{app_slug}/libdrmtap.so.0";',
            "DrmtapDL.INSTALLED",
        )
        _write_text(drmtap_dl, drmtap_content)

    desktop_entry = (
        "[Desktop Entry]\n"
        f"Name={app_name}\n"
        "GenericName=Acesso Remoto P2P\n"
        "Comment=Acesso remoto P2P direto com criptografia ponta a ponta\n"
        f"Exec={app_slug} %u\n"
        f"Icon={app_slug}\n"
        "Terminal=false\n"
        "Type=Application\n"
        "StartupNotify=true\n"
        "Categories=Network;RemoteAccess;GTK;\n"
        "Keywords=internet;linux;remote-control;p2p;zettiadesk;remote-desktop;\n"
        "Actions=new-window;\n"
        f"StartupWMClass={app_slug}\n\n"
        "[Desktop Action new-window]\n"
        "Name=Abrir Nova Janela\n"
        f"Exec={app_slug} %u\n"
    )
    _write_text(rustdesk_dir / "res/rustdesk.desktop", desktop_entry)

    link_desktop_entry = (
        "[Desktop Entry]\n"
        f"Name={app_name}\n"
        "NoDisplay=true\n"
        f"MimeType=x-scheme-handler/{app_slug};\n"
        f"TryExec={app_slug}\n"
        f"Exec={app_slug} %u\n"
        f"Icon={app_slug}\n"
        "Terminal=false\n"
        "Type=Application\n"
        "StartupNotify=false\n"
        f"StartupWMClass={app_slug}\n"
    )
    _write_text(rustdesk_dir / "res/rustdesk-link.desktop", link_desktop_entry)

    systemd_unit = (
        "[Unit]\n"
        f"Description={app_name} Acesso Remoto P2P\n"
        "Requires=network.target\n"
        "After=systemd-user-sessions.service\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"ExecStart=/usr/bin/{app_slug} --service\n"
        f'ExecStop=pkill -f "{app_slug} --"\n'
        f"PIDFile=/run/{app_slug}.pid\n"
        "KillMode=mixed\n"
        "TimeoutStopSec=30\n"
        "User=root\n"
        "LimitNOFILE=100000\n"
        'Environment="PULSE_LATENCY_MSEC=60" "PIPEWIRE_LATENCY=1024/48000"\n\n'
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    )
    _write_text(rustdesk_dir / "res/rustdesk.service", systemd_unit)
    _write_text(rustdesk_dir / f"res/{app_slug}.service", systemd_unit)

    postinst_script = (
        "#!/bin/bash\n"
        "set -e\n\n"
        'if [ "$1" = configure ]; then\n'
        "\tINITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
        f"\tln -f -s /usr/share/{app_slug}/{app_slug} /usr/bin/{app_slug}\n\n"
        '\tif [ "systemd" == "$INITSYS" ]; then\n'
        f"\t\tif [ -e /etc/systemd/system/{app_slug}.service ]; then\n"
        f"\t\t\trm -f /etc/systemd/system/{app_slug}.service /usr/lib/systemd/system/{app_slug}.service /usr/lib/systemd/user/{app_slug}.service >/dev/null 2>&1\n"
        "\t\tfi\n"
        "\t\tmkdir -p /usr/lib/systemd/system/\n"
        f"\t\tcp /usr/share/{app_slug}/files/systemd/{app_slug}.service /usr/lib/systemd/system/{app_slug}.service\n"
        "\t\tif [ -e /usr/bin/pkill ]; then\n"
        f'\t\t\tsed -i "s|pkill|/usr/bin/pkill|g" /usr/lib/systemd/system/{app_slug}.service\n'
        "\t\tfi\n"
        "\t\tsystemctl daemon-reload\n"
        f"\t\tsystemctl enable {app_slug}\n"
        f"\t\tsystemctl start {app_slug}\n"
        "\tfi\n\n"
        "\tif command -v gtk-update-icon-cache >/dev/null 2>&1; then\n"
        "\t\tgtk-update-icon-cache -f -t /usr/share/icons/hicolor >/dev/null 2>&1 || true\n"
        "\tfi\n"
        "\tif command -v update-desktop-database >/dev/null 2>&1; then\n"
        "\t\tupdate-desktop-database /usr/share/applications >/dev/null 2>&1 || true\n"
        "\tfi\n"
        "fi\n"
    )
    preinst_script = (
        "#!/bin/bash\n"
        "set -e\n\n"
        "case $1 in\n"
        "    install|upgrade)\n"
        "\t\tINITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
        '\t\tif [ "systemd" == "${INITSYS}" ]; then\n'
        f"\t\t\tservice {app_slug} stop || true\n"
        "\t\t\tsleep 1\n"
        "\t\t\trm -rf /usr/bin/libsciter-gtk.so\n"
        "\t\tfi\n"
        "        ;;\n"
        "esac\n\n"
        "exit 0\n"
    )
    prerm_script = (
        "#!/bin/bash\n"
        "set -e\n\n"
        "case $1 in\n"
        "    remove|upgrade)\n"
        "\t\tINITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
        f"\t\trm -f /usr/bin/{app_slug}\n\n"
        '\t\tif [ "systemd" == "${INITSYS}" ]; then\n'
        f"\t\t\tsystemctl stop {app_slug} || true\n"
        f"\t\t\tsystemctl disable {app_slug} || true\n"
        f"\t\t\trm -f /etc/systemd/system/{app_slug}.service /usr/lib/systemd/system/{app_slug}.service || true\n"
        f"\t\t\tserverUser=$(ps -ef | grep -E '{app_slug} +--server' | grep -v 'sudo ' | awk '{{print $1}}' | head -1)\n"
        '\t\t\tif [ "$serverUser" != "" ] && [ "$serverUser" != "root" ]; then\n'
        f"\t\t\t\tsystemctl --machine=${{serverUser}}@.host --user stop {app_slug} >/dev/null 2>&1 || true\n"
        "\t\t\tfi\n"
        f"\t\t\trm -f /usr/lib/systemd/user/{app_slug}.service >/dev/null 2>&1 || true\n"
        "\t\tfi\n"
        "        ;;\n"
        "esac\n\n"
        "exit 0\n"
    )
    postrm_script = (
        "#!/bin/bash\n"
        "set -e\n\n"
        "case $1 in\n"
        "    purge)\n"
        f"\t\trm -rf /root/.config/{app_slug} || true\n"
        "        ;;\n"
        "esac\n\n"
        "exit 0\n"
    )
    _write_text(rustdesk_dir / "res/DEBIAN/postinst", postinst_script, executable=True)
    _write_text(rustdesk_dir / "res/DEBIAN/preinst", preinst_script, executable=True)
    _write_text(rustdesk_dir / "res/DEBIAN/prerm", prerm_script, executable=True)
    _write_text(rustdesk_dir / "res/DEBIAN/postrm", postrm_script, executable=True)

    build_py = rustdesk_dir / "build.py"
    build_content = _read_text(build_py)
    if ZETTIA_HASH_MARKER not in build_content:
        build_content = _replace_once(
            build_content,
            r'content = """Package: rustdesk',
            f'{ZETTIA_HASH_MARKER}\n    content = """Package: {app_slug}',
            "BuildPy.control_package",
        )
        build_content = _replace_once(
            build_content,
            r"Maintainer: rustdesk <info@rustdesk\.com>",
            "Maintainer: Zettia <zettia@zettia.com.br>",
            "BuildPy.control_maintainer",
        )
        build_content = _replace_once(
            build_content,
            r"Homepage: https://rustdesk\.com",
            "Homepage: https://desk.zettia.com.br",
            "BuildPy.control_homepage",
        )
        build_content = _replace_once(
            build_content,
            r"Conflicts: rustdesk-unattended-wayland",
            f"Conflicts: {app_slug}-unattended-wayland",
            "BuildPy.control_conflicts",
        )
        build_content = _replace_once(
            build_content,
            r"Replaces: rustdesk-unattended-wayland",
            f"Replaces: {app_slug}-unattended-wayland",
            "BuildPy.control_replaces",
        )
        build_content = _replace_once(
            build_content,
            r"Description: A remote control software\.",
            f"Description: {app_name} - Acesso remoto P2P direto com criptografia ponta a ponta.",
            "BuildPy.control_description",
        )
        build_content = _replace_once(
            build_content,
            r"DRMTAP_DLOPEN_MARKER = b'/usr/lib/rustdesk/libdrmtap\.so\.0'",
            f"DRMTAP_DLOPEN_MARKER = b'/usr/lib/{app_slug}/libdrmtap.so.0'",
            "BuildPy.DRMTAP_DLOPEN_MARKER",
        )
        build_content = build_content.replace(
            "tmpdeb/usr/lib/rustdesk",
            f"tmpdeb/usr/lib/{app_slug}",
        )
        build_content = _replace_once(
            build_content,
            r"tmpdeb/usr/share/rustdesk/lib/librustdesk\.so",
            f"tmpdeb/usr/share/{app_slug}/lib/librustdesk.so",
            "BuildPy.assert_drm_lib",
        )
        build_content = _replace_once(
            build_content,
            r"glob\.glob\('tmpdeb/usr/share/rustdesk/rustdesk'\)",
            f"glob.glob('tmpdeb/usr/share/{app_slug}/{app_slug}')",
            "BuildPy.assert_drm_bin",
        )

        deb_block_pattern = (
            r"(def build_flutter_deb\(version, features\):.*?\n)"
            r"(    if not skip_cargo:.*?\n.*?\n.*?\n)"
            r"    os\.chdir\('flutter'\)\n"
            r"    system2\('flutter build linux --release'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/bin/'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/rustdesk'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/rustdesk/files/systemd/'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/icons/hicolor/256x256/apps/'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/icons/hicolor/scalable/apps/'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/applications/'\)\n"
            r"    system2\('mkdir -p tmpdeb/usr/share/polkit-1/actions'\)\n"
            r"    system2\('rm tmpdeb/usr/bin/rustdesk \|\| true'\)\n"
            r"    system2\(\n"
            r"        f'cp -r \{flutter_build_dir\}/\* tmpdeb/usr/share/rustdesk/'\)\n"
            r"    system2\(\n"
            r"        'cp \.\./res/rustdesk\.service tmpdeb/usr/share/rustdesk/files/systemd/'\)\n"
            r"    system2\(\n"
            r"        'cp \.\./res/128x128@2x\.png tmpdeb/usr/share/icons/hicolor/256x256/apps/rustdesk\.png'\)\n"
            r"    system2\(\n"
            r"        'cp \.\./res/scalable\.svg tmpdeb/usr/share/icons/hicolor/scalable/apps/rustdesk\.svg'\)\n"
            r"    system2\(\n"
            r"        'cp \.\./res/rustdesk\.desktop tmpdeb/usr/share/applications/rustdesk\.desktop'\)\n"
            r"    system2\(\n"
            r"        'cp \.\./res/rustdesk-link\.desktop tmpdeb/usr/share/applications/rustdesk-link\.desktop'\)\n"
            r"    system2\(\n"
            r'        "echo \\"#!/bin/sh\\" >> tmpdeb/usr/share/rustdesk/files/polkit && chmod a\+x tmpdeb/usr/share/rustdesk/files/polkit"\)'
        )
        deb_block_repl = (
            r"\1\2"
            "    os.chdir('flutter')\n"
            "    system2('flutter build linux --release')\n"
            "    system2('mkdir -p tmpdeb/usr/bin/')\n"
            f"    system2('mkdir -p tmpdeb/usr/share/{app_slug}')\n"
            f"    system2('mkdir -p tmpdeb/usr/share/{app_slug}/files/systemd/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/256x256/apps/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/128x128/apps/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/64x64/apps/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/32x32/apps/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/scalable/apps/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/applications/')\n"
            "    system2('mkdir -p tmpdeb/usr/share/polkit-1/actions')\n"
            f"    system2('rm tmpdeb/usr/bin/{app_slug} || true')\n"
            "    system2(\n"
            f"        f'cp -r {{flutter_build_dir}}/* tmpdeb/usr/share/{app_slug}/')\n"
            "    system2(\n"
            f"        'cp ../res/{app_slug}.service tmpdeb/usr/share/{app_slug}/files/systemd/{app_slug}.service')\n"
            "    system2(\n"
            f"        'cp ../res/128x128@2x.png tmpdeb/usr/share/icons/hicolor/256x256/apps/{app_slug}.png')\n"
            "    system2(\n"
            f"        'cp ../res/128x128.png tmpdeb/usr/share/icons/hicolor/128x128/apps/{app_slug}.png')\n"
            "    system2(\n"
            f"        'cp ../res/64x64.png tmpdeb/usr/share/icons/hicolor/64x64/apps/{app_slug}.png')\n"
            "    system2(\n"
            f"        'cp ../res/32x32.png tmpdeb/usr/share/icons/hicolor/32x32/apps/{app_slug}.png')\n"
            "    system2(\n"
            f"        'cp ../res/scalable.svg tmpdeb/usr/share/icons/hicolor/scalable/apps/{app_slug}.svg')\n"
            "    system2(\n"
            f"        'cp ../res/rustdesk.desktop tmpdeb/usr/share/applications/{app_slug}.desktop')\n"
            "    system2(\n"
            f"        'cp ../res/rustdesk-link.desktop tmpdeb/usr/share/applications/{app_slug}-link.desktop')\n"
            "    system2(\n"
            f'        "echo \\"#!/bin/sh\\" >> tmpdeb/usr/share/{app_slug}/files/polkit && chmod a+x tmpdeb/usr/share/{app_slug}/files/polkit")'
        )
        build_content = _replace_once(
            build_content,
            deb_block_pattern,
            deb_block_repl,
            "BuildPy.build_flutter_deb_stage",
            flags=re.DOTALL,
        )

        deb_pkg_pattern = (
            r"    system2\('dpkg-deb -b tmpdeb rustdesk\.deb;'\)\n\n"
            r"    system2\('/bin/rm -rf tmpdeb/'\)\n"
            r"    system2\('/bin/rm -rf \.\./res/DEBIAN/control'\)\n"
            r"    os\.rename\('rustdesk\.deb', '\.\./rustdesk-%s\.deb' % version\)"
        )
        deb_pkg_repl = (
            f"    system2('dpkg-deb -Zxz -b tmpdeb {app_slug}.deb;')\n\n"
            "    system2('/bin/rm -rf tmpdeb/')\n"
            "    system2('/bin/rm -rf ../res/DEBIAN/control')\n"
            f"    os.rename('{app_slug}.deb', '../{app_slug}.deb')"
        )
        build_content = _replace_once(
            build_content,
            deb_pkg_pattern,
            deb_pkg_repl,
            "BuildPy.build_flutter_deb_pkg",
        )
        _write_text(build_py, build_content)

    logger.info("Identidade Linux (.desktop, systemd, DEBIAN e build.py) aplicada para '%s'.", app_slug)


def patch_android_branding_and_icons(
    rustdesk_dir: Path,
    assets_dir: Path,
    app_name: str,
) -> None:
    """Aplica applicationId (preservando namespace JNI), labels, deep link e ícones adaptativos no Android."""
    app_slug = app_name.lower()
    gradle_path = rustdesk_dir / "flutter/android/app/build.gradle"
    manifest_path = rustdesk_dir / "flutter/android/app/src/main/AndroidManifest.xml"
    if not gradle_path.is_file() or not manifest_path.is_file():
        return

    gradle_txt = _read_text(gradle_path)
    if ZETTIA_BRAND_MARKER not in gradle_txt:
        gradle_txt = _replace_once(
            gradle_txt,
            r'applicationId\s+"com\.carriez\.flutter_hbb"',
            f'{ZETTIA_BRAND_MARKER}\n        applicationId "br.com.zettia.{app_slug}"',
            "AndroidGradle.applicationId",
        )
        _write_text(gradle_path, gradle_txt)

    manifest_txt = _read_text(manifest_path)
    if "Zettiadesk-Applied" not in manifest_txt:
        manifest_txt = _replace_once(
            manifest_txt,
            r'android:label="RustDesk"',
            f'android:label="{app_name}"',
            "AndroidManifest.appLabel",
        )
        manifest_txt = _replace_once(
            manifest_txt,
            r'android:label="RustDesk Input"',
            f'android:label="{app_name} Controle Remoto"',
            "AndroidManifest.inputLabel",
        )
        manifest_txt = _replace_once(
            manifest_txt,
            r'<data android:scheme="rustdesk" />',
            f'<data android:scheme="{app_slug}" />',
            "AndroidManifest.scheme",
        )
        manifest_txt = manifest_txt.lstrip("\ufeff")
        if re.match(r"^\s*<\?xml[^?]*\?>", manifest_txt):
            manifest_txt = _replace_once(
                manifest_txt.lstrip(),
                r"(<\?xml[^?]*\?>\s*\r?\n?)",
                r"\1<!-- Zettiadesk-Applied GNU AGPL-3.0 -->\n",
                "AndroidManifest.xmlProlog",
            )
        else:
            manifest_txt = f"<!-- Zettiadesk-Applied GNU AGPL-3.0 -->\n{manifest_txt}"
        try:
            ET.fromstring(manifest_txt)
        except ET.ParseError as exc:
            raise BrandingError(f"AndroidManifest.xml inválido após customização: {exc}") from exc
        _write_text(manifest_path, manifest_txt)

    ico_src = assets_dir / "app_icon.ico"
    if not ico_src.is_file():
        raise BrandingError(f"Ícone obrigatório não encontrado: {ico_src}")
    png_frames = _extract_pngs_from_ico(ico_src)
    res_dir = rustdesk_dir / "flutter/android/app/src/main/res"

    def _best(size: int) -> bytes:
        return png_frames.get(size) or png_frames.get(256) or png_frames[max(png_frames)]

    density_sizes = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 64,
        "mipmap-xhdpi": 128,
        "mipmap-xxhdpi": 256,
        "mipmap-xxxhdpi": 256,
    }
    for folder, size in density_sizes.items():
        d = res_dir / folder
        d.mkdir(parents=True, exist_ok=True)
        payload = _best(size)
        (d / "ic_launcher.png").write_bytes(payload)
        (d / "ic_launcher_foreground.png").write_bytes(payload)

    _write_text(
        res_dir / "values/zettiadesk_colors.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<resources>\n'
        '    <color name="zettiadesk_icon_bg">#0F172A</color>\n'
        '</resources>\n',
    )
    adaptive_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/zettiadesk_icon_bg" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '</adaptive-icon>\n'
    )
    _write_text(res_dir / "mipmap-anydpi-v26/ic_launcher.xml", adaptive_xml)
    _write_text(res_dir / "mipmap-anydpi-v26/ic_launcher_round.xml", adaptive_xml)

    main_service_path = rustdesk_dir / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt"
    if main_service_path.is_file():
        ms_txt = _read_text(main_service_path)
        if ZETTIA_BRAND_MARKER not in ms_txt:
            ms_txt = _replace_once(
                ms_txt,
                r'const val DEFAULT_NOTIFY_TITLE = "RustDesk"',
                f'{ZETTIA_BRAND_MARKER}\nconst val DEFAULT_NOTIFY_TITLE = "{app_name}"',
                "AndroidMainService.notifyTitle",
            )
            ms_txt = _replace_once(
                ms_txt,
                r'val channelId = "RustDesk"',
                f'val channelId = "{app_name}"',
                "AndroidMainService.channelId",
            )
            ms_txt = _replace_once(
                ms_txt,
                r'val channelName = "RustDesk Service"',
                f'val channelName = "Serviço {app_name}"',
                "AndroidMainService.channelName",
            )
            ms_txt = _replace_once(
                ms_txt,
                r'description = "RustDesk Service Channel"',
                f'description = "Canal do serviço {app_name}"',
                "AndroidMainService.channelDescription",
            )
            _write_text(main_service_path, ms_txt)

    boot_receiver_path = rustdesk_dir / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt"
    if boot_receiver_path.is_file():
        br_txt = _read_text(boot_receiver_path)
        if ZETTIA_BRAND_MARKER not in br_txt:
            br_txt = _replace_once(
                br_txt,
                r'Toast\.makeText\(context,\s*"RustDesk is Open",\s*Toast\.LENGTH_LONG\)\.show\(\)',
                f'{ZETTIA_BRAND_MARKER}\n            Toast.makeText(context, "{app_name} está ativo", Toast.LENGTH_LONG).show()',
                "AndroidBootReceiver.toast",
            )
            _write_text(boot_receiver_path, br_txt)

    doc_logs_path = rustdesk_dir / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentLogs.kt"
    if doc_logs_path.is_file():
        dl_txt = _read_text(doc_logs_path)
        if ZETTIA_BRAND_MARKER not in dl_txt:
            dl_txt = _replace_once(
                dl_txt,
                r'val name = "rustdesk-\$\{System\.currentTimeMillis\(\)\}-\$\{UUID\.randomUUID\(\)\}\.txt"',
                f'{ZETTIA_BRAND_MARKER}\n        val name = "{app_slug}-${{System.currentTimeMillis()}}-${{UUID.randomUUID()}}.txt"',
                "AndroidDocumentLogs.name",
            )
            dl_txt = _replace_once(
                dl_txt,
                r'private val LOG_NAME = Regex\("rustdesk-\[0-9\]\+-\[0-9a-f-\]\{36\}\\\\\.txt"\)',
                f'private val LOG_NAME = Regex("{app_slug}-[0-9]+-[0-9a-f-]{{36}}\\\\\\\\.txt")',
                "AndroidDocumentLogs.regex",
            )
            _write_text(doc_logs_path, dl_txt)
            logger.info("Nome dos arquivos de log Android alterado para '%s-*.txt' em DocumentLogs.kt.", app_slug)

    doc_tree_path = rustdesk_dir / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentTree.kt"
    if doc_tree_path.is_file():
        dt_txt = _read_text(doc_tree_path)
        if ZETTIA_BRAND_MARKER not in dt_txt:
            dt_txt = _replace_once(
                dt_txt,
                r'return "\.rustdesk-\$\{UUID\.randomUUID\(\)\}\.\$purpose\$extension"',
                f'{ZETTIA_BRAND_MARKER}\n            return ".{app_slug}-${{UUID.randomUUID()}}.$purpose$extension"',
                "AndroidDocumentTree.tempName",
            )
            _write_text(doc_tree_path, dt_txt)

    main_activity_path = rustdesk_dir / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainActivity.kt"
    if main_activity_path.is_file():
        ma_txt = _read_text(main_activity_path)
        if ZETTIA_BRAND_MARKER not in ma_txt:
            ma_txt = (
                ma_txt.replace('".rustdesk-import-"', f'".{app_slug}-import-"')
                .replace('".rustdesk-import-dir-"', f'".{app_slug}-import-dir-"')
                .replace('".rustdesk-import-backup-"', f'".{app_slug}-import-backup-"')
            )
            ma_txt = _replace_once(
                ma_txt,
                r"(package com\.carriez\.flutter_hbb\s*\r?\n)",
                rf"\1{ZETTIA_BRAND_MARKER}\n",
                "AndroidMainActivity.marker",
            )
            _write_text(main_activity_path, ma_txt)

    strings_xml_path = rustdesk_dir / "flutter/android/app/src/main/res/values/strings.xml"
    if strings_xml_path.is_file():
        sx_txt = _read_text(strings_xml_path).lstrip("\ufeff")
        if "Zettiadesk-Applied" not in sx_txt:
            sx_txt = _replace_once(
                sx_txt,
                r'<string name="app_name">RustDesk</string>',
                f'<string name="app_name">{app_name}</string>',
                "AndroidStrings.appName",
            )
            sx_txt = _replace_once(
                sx_txt,
                r'<string name="accessibility_service_description">[^<]*</string>',
                f'<string name="accessibility_service_description">Permite que um técnico autorizado controle seu celular por toque e digitação durante uma sessão de suporte remoto do {app_name}.</string>',
                "AndroidStrings.accessibilityDesc",
            )
            sx_txt = _replace_once(
                sx_txt,
                r'<string name="foreground_service_special_use_subtype">[^<]*</string>',
                f'<string name="foreground_service_special_use_subtype">Mantém o serviço de acesso remoto {app_name} disponível para conexões autorizadas e notificações em primeiro plano.</string>',
                "AndroidStrings.fgsSubtype",
            )
            if re.match(r"^\s*<\?xml[^?]*\?>", sx_txt):
                sx_txt = _replace_once(
                    sx_txt.lstrip(),
                    r"(<\?xml[^?]*\?>\s*\r?\n?)",
                    r"\1<!-- Zettiadesk-Applied GNU AGPL-3.0 -->\n",
                    "AndroidStrings.xmlProlog",
                )
            else:
                sx_txt = _replace_once(
                    sx_txt,
                    r"(<resources[^>]*>\s*\r?\n?)",
                    r"\1    <!-- Zettiadesk-Applied GNU AGPL-3.0 -->\n",
                    "AndroidStrings.resourcesMarker",
                )
            try:
                ET.fromstring(sx_txt)
            except ET.ParseError as exc:
                raise BrandingError(f"strings.xml inválido após customização: {exc}") from exc
            _write_text(strings_xml_path, sx_txt)

    logger.info("Identidade Android (applicationId br.com.zettia.%s, notificações, strings e ícones adaptativos) aplicada.", app_slug)


def patch_mobile_flutter_ui(rustdesk_dir: Path, app_name: str) -> None:
    """Adapta UI mobile (oculta servidor manual, Sobre AGPL-3.0/LGPD e Prominent Disclosure AccessibilityService)."""
    settings_path = rustdesk_dir / "flutter/lib/mobile/pages/settings_page.dart"
    if settings_path.is_file():
        st_txt = _read_text(settings_path)
        if ZETTIA_BRAND_MARKER not in st_txt:
            st_txt = _insert_import_once(
                st_txt,
                "import 'package:flutter_hbb/zettiadesk/zettia_build_config.dart';",
            )
            st_txt = _insert_import_once(
                st_txt,
                "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
            )
            st_txt = _replace_once(
                st_txt,
                r"const url = 'https://rustdesk\.com/';",
                f"{ZETTIA_BRAND_MARKER}\nconst url = 'https://desk.zettia.com.br/';",
                "MobileSettings.url",
            )
            st_txt = _replace_once(
                st_txt,
                r"_hideServer\s*=\s*\n\s*bind\.mainGetBuildinOption\(key:\s*kOptionHideServerSetting\)\s*==\s*'Y';",
                "_hideServer = true;",
                "MobileSettings.hideServer",
            )
            about_replacement = (
                "void showAbout(OverlayDialogManager dialogManager) {\n"
                "  dialogManager.show((setState, close, context) {\n"
                "    return CustomAlertDialog(\n"
                f"      title: const Text('Sobre o {app_name}'),\n"
                "      content: SingleChildScrollView(\n"
                "        child: Column(\n"
                "          mainAxisSize: MainAxisSize.min,\n"
                "          crossAxisAlignment: CrossAxisAlignment.start,\n"
                "          children: [\n"
                "            Text('Versão: $version'),\n"
                "            const SizedBox(height: 8),\n"
                "            const Text('Acesso remoto P2P com criptografia ponta a ponta (Curve25519 / NaCl).'),\n"
                "            const SizedBox(height: 8),\n"
                "            const Text('Idealizado por Carlos Eduardo Inácio Vieira (Zettia) em parceria de engenharia com Antigravity (Google DeepMind).', style: TextStyle(fontSize: 12)),\n"
                "            const SizedBox(height: 8),\n"
                "            const Text('LGPD: eventuais gravações ficam sempre sob controle e armazenamento próprio do cliente (nunca nos servidores Zettia).', style: TextStyle(fontSize: 12)),\n"
                "            const SizedBox(height: 8),\n"
                f"            const Text('Derivado do projeto aberto RustDesk sob GNU AGPL-3.0. Sem afiliação oficial com a marca RustDesk.', style: TextStyle(fontSize: 11.5)),\n"
                "            const SizedBox(height: 12),\n"
                "            Wrap(\n"
                "              spacing: 8,\n"
                "              runSpacing: 6,\n"
                "              children: [\n"
                "                ElevatedButton(\n"
                "                  onPressed: () {\n"
                "                    close();\n"
                "                    showDialog<void>(context: context, builder: (_) => const ZettiaLicenseDialog());\n"
                "                  },\n"
                "                  child: const Text('Licença / Plano'),\n"
                "                ),\n"
                "                if (!kZettiaPlayStoreFlavor)\n"
                "                  OutlinedButton(\n"
                "                    onPressed: () {\n"
                "                      close();\n"
                "                      showDialog<void>(context: context, builder: (_) => const ZettiaPixDialog(origem: 'app_rodape'));\n"
                "                    },\n"
                "                    child: const Text('Apoiar (PIX)'),\n"
                "                  ),\n"
                "                TextButton(\n"
                "                  onPressed: () => launchUrl(Uri.parse(kZettiaPrivacyUrl)),\n"
                "                  child: const Text('Privacidade'),\n"
                "                ),\n"
                "                TextButton(\n"
                "                  onPressed: () => launchUrl(Uri.parse('https://github.com/careduvie/zettiadesk')),\n"
                "                  child: const Text('GitHub (AGPL-3.0)'),\n"
                "                ),\n"
                "              ],\n"
                "            ),\n"
                "          ],\n"
                "        ),\n"
                "      ),\n"
                "      actions: const [],\n"
                "    );\n"
                "  }, clickMaskDismiss: true, backDismiss: true);\n"
                "}"
            )
            st_txt = _replace_once(
                st_txt,
                r"void showAbout\(OverlayDialogManager dialogManager\)\s*\{.*?\n\}",
                about_replacement,
                "MobileSettings.showAbout",
                flags=re.DOTALL,
            )
            if "launchUrlString('https://rustdesk.com/privacy.html')," in st_txt:
                st_txt = st_txt.replace(
                    "launchUrlString('https://rustdesk.com/privacy.html'),",
                    "launchUrlString('https://desk.zettia.com.br/privacidade.html'),",
                )
            _write_text(settings_path, st_txt)
            logger.info("Mobile settings_page.dart adaptado para %s.", app_name)

    server_path = rustdesk_dir / "flutter/lib/mobile/pages/server_page.dart"
    if server_path.is_file():
        sv_txt = _read_text(server_path)
        if "showZettiaAccessibilityDisclosure" not in sv_txt:
            sv_txt = _insert_import_once(
                sv_txt,
                "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
            )
            sv_txt = _replace_once(
                sv_txt,
                r'PermissionRow\(\s*\n\s*translate\("Input Control"\),\s*\n\s*serverModel\.inputOk,\s*\n\s*serverModel\.toggleInput,\s*\n\s*\),',
                (
                    f"{ZETTIA_BRAND_MARKER}\n"
                    '          PermissionRow(\n'
                    '            translate("Input Control"),\n'
                    '            serverModel.inputOk,\n'
                    '            () async {\n'
                    '              if (!serverModel.inputOk) {\n'
                    '                final ok = await showZettiaAccessibilityDisclosure(context);\n'
                    '                if (!ok) return;\n'
                    '              }\n'
                    '              serverModel.toggleInput();\n'
                    '            },\n'
                    '          ),'
                ),
                "MobileServer.inputControlDisclosure",
            )
            _write_text(server_path, sv_txt)
            logger.info("Prominent Disclosure de AccessibilityService aplicada em mobile/pages/server_page.dart.")
        if "Iniciar serviço e gerar ID" not in sv_txt:
            sv_txt = _replace_once(
                sv_txt,
                r'Text\(translate\("android_start_service_tip"\),\s*\n\s*style:\s*\n\s*const TextStyle\(fontSize: 12, color: MyTheme\.darkGray\)\)\s*\n\s*\.marginOnly\(bottom: 8\),\s*\n\s*ElevatedButton\.icon\(\s*\n\s*icon: const Icon\(Icons\.play_arrow\),\s*\n\s*onPressed: \(\) \{\s*\n\s*if \(gFFI\.userModel\.userName\.value\.isEmpty &&\s*\n\s*bind\.mainGetLocalOption\(key: "show-scam-warning"\) !=\s*\n\s*"N"\) \{\s*\n\s*showScamWarning\(context, serverModel\);\s*\n\s*\} else \{\s*\n\s*serverModel\.toggleService\(\);\s*\n\s*\}\s*\n\s*\},\s*\n\s*label: Text\(translate\("Start service"\)\)\)',
                (
                    f"{ZETTIA_BRAND_MARKER}\n"
                    '            const Text(\n'
                    '              \'Toque abaixo para iniciar o serviço, gerar o ID deste aparelho e permitir acesso remoto pelo PC.\',\n'
                    '              style: TextStyle(fontSize: 12, color: MyTheme.darkGray),\n'
                    '            ).marginOnly(bottom: 8),\n'
                    '            ElevatedButton.icon(\n'
                    '              icon: const Icon(Icons.play_arrow),\n'
                    '              onPressed: () => serverModel.toggleService(),\n'
                    '              label: const Text(\'Iniciar serviço e gerar ID\'),\n'
                    '            )'
                ),
                "MobileServer.startServiceDirect",
            )
            _write_text(server_path, sv_txt)
            logger.info("Botão 'Iniciar serviço e gerar ID' (sem aviso rosa de 12s) aplicado em mobile/pages/server_page.dart.")
        if "showScamWarning(context, serverModel)" in sv_txt:
            sv_txt = _replace_once(
                sv_txt,
                r'PermissionRow\(\s*\n\s*translate\("Screen Capture"\),\s*\n\s*serverModel\.mediaOk,\s*\n\s*!serverModel\.mediaOk &&\s*\n\s*gFFI\.userModel\.userName\.value\.isEmpty &&\s*\n\s*bind\.mainGetLocalOption\(key: "show-scam-warning"\) != "N"\s*\n\s*\? \(\) => showScamWarning\(context, serverModel\)\s*\n\s*: serverModel\.toggleService\)',
                (
                    'PermissionRow(\n'
                    '              translate("Screen Capture"),\n'
                    '              serverModel.mediaOk,\n'
                    '              serverModel.toggleService)'
                ),
                "MobileServer.screenCaptureDirect",
            )
            _write_text(server_path, sv_txt)
            logger.info("Switch 'Captura de Tela' sem showScamWarning aplicado em mobile/pages/server_page.dart.")
        if "translate('RustDesk storage')" in sv_txt:
            sv_txt = sv_txt.replace("translate('RustDesk storage')", f"'Armazenamento interno do {app_name}'")
            _write_text(server_path, sv_txt)
            logger.info("Texto 'Armazenamento interno do %s' aplicado em mobile/pages/server_page.dart.", app_name)

    server_model_path = rustdesk_dir / "flutter/lib/models/server_model.dart"
    if server_model_path.is_file():
        sm_txt = _read_text(server_model_path)
        if ZETTIA_BRAND_MARKER not in sm_txt:
            sm_pattern = (
                r"    \} else \{\s*\n"
                r"      if \(isAndroid\) \{\s*\n"
                r"        try \{\s*\n"
                r"          await AndroidDocuments\.requireLogFolder\(\);\s*\n"
                r"          await showAndroidFileTransferSetup\(gFFI\);\s*\n"
                r"        \} catch \(_\) \{\s*\n"
                r"          debugPrint\('Folder setup failed; continuing service startup'\);\s*\n"
                r"        \}\s*\n"
                r"      \}\s*\n"
                r"      await checkRequestNotificationPermission\(\);\s*\n"
                r"      if \(bind\.mainGetLocalOption\(key: kOptionDisableFloatingWindow\) != 'Y'\) \{\s*\n"
                r"        await checkFloatingWindowPermission\(\);\s*\n"
                r"      \}\s*\n"
                r"      final res = await parent\.target\?\.dialogManager\s*\n"
                r"          \.show<bool>\(\(setState, close, context\) \{.*?"
                r"      if \(res == true\) \{\s*\n"
                r"        startService\(\);\s*\n"
                r"      \}\s*\n"
                r"    \}"
            )
            sm_repl = (
                "    } else {\n"
                f"      {ZETTIA_BRAND_MARKER}\n"
                "      if (isAndroid) {\n"
                "        try {\n"
                "          await AndroidDocuments.workspace(share: true);\n"
                "          await bind.setLocalFlutterOption(\n"
                "              k: 'android-file-transfer-folder-setup', v: 'Y');\n"
                "        } catch (_) {\n"
                "          debugPrint('Workspace auto-setup skipped');\n"
                "        }\n"
                "      }\n"
                "      await checkRequestNotificationPermission();\n"
                "      await startService();\n"
                "    }"
            )
            sm_txt = _replace_once(
                sm_txt,
                sm_pattern,
                sm_repl,
                "ServerModel.toggleServiceAutoWorkspace",
                flags=re.DOTALL,
            )
            _write_text(server_model_path, sm_txt)
            logger.info("Fluxo enxuto (diretório automático, sem sobreposição forçada e sem pop-up redundante) aplicado em server_model.dart.")

    mob_conn_path = rustdesk_dir / "flutter/lib/mobile/pages/connection_page.dart"
    if mob_conn_path.is_file():
        mc_txt = _read_text(mob_conn_path)
        if ZETTIA_BRAND_MARKER not in mc_txt:
            mc_txt = _insert_import_once(
                mc_txt,
                "import 'package:flutter/services.dart';",
            )
            mc_txt = _insert_import_once(
                mc_txt,
                "import 'package:flutter_hbb/zettiadesk/zettia_widgets.dart';",
            )
            id_card_block = (
                f"          {ZETTIA_BRAND_MARKER}\n"
                "          const ZettiaUpdateBanner(),\n"
                "          if (isAndroid)\n"
                "            AnimatedBuilder(\n"
                "              animation: gFFI.serverModel,\n"
                "              builder: (context, _) {\n"
                "                final sm = gFFI.serverModel;\n"
                "                final idTxt = sm.serverId.text.trim();\n"
                "                final zp = ZettiaPalette.of(context);\n"
                "                return Container(\n"
                "                  margin: const EdgeInsets.only(top: 6, bottom: 10),\n"
                "                  padding: const EdgeInsets.all(12),\n"
                "                  decoration: BoxDecoration(\n"
                "                    color: zp.accentSurface,\n"
                "                    borderRadius: BorderRadius.circular(12),\n"
                "                    border: Border.all(color: zp.accentBorder),\n"
                "                  ),\n"
                "                  child: sm.isStart\n"
                "                      ? Column(\n"
                "                          mainAxisSize: MainAxisSize.min,\n"
                "                          children: [\n"
                "                            Row(\n"
                "                              children: [\n"
                "                                Icon(Icons.smartphone, color: zp.accentText),\n"
                "                                const SizedBox(width: 10),\n"
                "                                Expanded(\n"
                "                                  child: Column(\n"
                "                                    crossAxisAlignment: CrossAxisAlignment.start,\n"
                "                                    children: [\n"
                "                                      Text(\n"
                "                                        'ID deste aparelho (acesso pelo PC)',\n"
                "                                        style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: zp.textMuted),\n"
                "                                      ),\n"
                "                                      const SizedBox(height: 2),\n"
                "                                      Text(\n"
                "                                        idTxt.isEmpty ? 'Gerando...' : idTxt,\n"
                "                                        style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold, color: zp.textPrimary),\n"
                "                                      ),\n"
                "                                    ],\n"
                "                                  ),\n"
                "                                ),\n"
                "                                IconButton(\n"
                "                                  tooltip: 'Copiar ID',\n"
                "                                  icon: Icon(Icons.copy_outlined, color: zp.textPrimary),\n"
                "                                  onPressed: idTxt.isEmpty\n"
                "                                      ? null\n"
                "                                      : () {\n"
                "                                          Clipboard.setData(ClipboardData(text: idTxt));\n"
                "                                          showToast(translate('Copied'));\n"
                "                                        },\n"
                "                                ),\n"
                "                              ],\n"
                "                            ),\n"
                "                            const Divider(height: 16),\n"
                "                            sm.inputOk\n"
                "                                ? Row(\n"
                "                                    children: [\n"
                "                                      Icon(Icons.touch_app, size: 18, color: zp.accentText),\n"
                "                                      const SizedBox(width: 8),\n"
                "                                      Expanded(\n"
                "                                        child: Text(\n"
                "                                          'Controle por toque ativo (PC pode manipular)',\n"
                "                                          style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: zp.accentText),\n"
                "                                        ),\n"
                "                                      ),\n"
                "                                    ],\n"
                "                                  )\n"
                "                                : Row(\n"
                "                                    children: [\n"
                "                                      Icon(Icons.touch_app_outlined, size: 18, color: zp.warning),\n"
                "                                      const SizedBox(width: 8),\n"
                "                                      Expanded(\n"
                "                                        child: Text(\n"
                "                                          'Somente visualização — ative para o PC manipular',\n"
                "                                          style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: zp.textPrimary),\n"
                "                                        ),\n"
                "                                      ),\n"
                "                                      const SizedBox(width: 8),\n"
                "                                      ElevatedButton(\n"
                "                                        onPressed: () async {\n"
                "                                          final ok = await showZettiaAccessibilityDisclosure(context);\n"
                "                                          if (ok) sm.toggleInput();\n"
                "                                        },\n"
                "                                        style: ElevatedButton.styleFrom(\n"
                "                                          backgroundColor: zp.accent,\n"
                "                                          foregroundColor: zp.onAccent,\n"
                "                                        ),\n"
                "                                        child: const Text('Ativar controle'),\n"
                "                                      ),\n"
                "                                    ],\n"
                "                                  ),\n"
                "                          ],\n"
                "                        )\n"
                "                      : Row(\n"
                "                          children: [\n"
                "                            Icon(Icons.qr_code_2, color: zp.accentText),\n"
                "                            const SizedBox(width: 10),\n"
                "                            Expanded(\n"
                "                              child: Column(\n"
                "                                crossAxisAlignment: CrossAxisAlignment.start,\n"
                "                                children: [\n"
                "                                  Text(\n"
                "                                    'Receber acesso pelo PC',\n"
                "                                    style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700, color: zp.textPrimary),\n"
                "                                  ),\n"
                "                                  Text(\n"
                "                                    'Inicie o serviço para gerar o ID deste aparelho.',\n"
                "                                    style: TextStyle(fontSize: 11.5, color: zp.textMuted),\n"
                "                                  ),\n"
                "                                ],\n"
                "                              ),\n"
                "                            ),\n"
                "                            const SizedBox(width: 8),\n"
                "                            ElevatedButton(\n"
                "                              onPressed: () {\n"
                "                                sm.fetchID();\n"
                "                                sm.toggleService();\n"
                "                              },\n"
                "                              style: ElevatedButton.styleFrom(\n"
                "                                backgroundColor: zp.accent,\n"
                "                                foregroundColor: zp.onAccent,\n"
                "                              ),\n"
                "                              child: const Text('Gerar ID'),\n"
                "                            ),\n"
                "                          ],\n"
                "                        ),\n"
                "                );\n"
                "              },\n"
                "            ),\n"
                "          _buildRemoteIDTextField(),"
            )
            mc_txt = _replace_once(
                mc_txt,
                r"if \(!bind\.isCustomClient\(\) && !isIOS\)\s*\n\s*Obx\(\(\) => _buildUpdateUI\(stateGlobal\.updateUrl\.value\)\),\s*\n\s*_buildRemoteIDTextField\(\),",
                id_card_block,
                "MobileConnection.idCard",
            )
            _write_text(mob_conn_path, mc_txt)
            logger.info("Card 'Gerar ID' / ID do aparelho aplicado em mobile/pages/connection_page.dart.")


def patch_rust_translations(rustdesk_dir: Path, app_name: str) -> None:
    """Substitui o nome visível 'RustDesk' apenas nos valores traduzidos em src/lang/*.rs (preserva chaves e URLs)."""
    lang_dir = rustdesk_dir / "src/lang"
    if not lang_dir.is_dir():
        return

    entry_re = re.compile(r'^(\s*\("(?:[^"\\]|\\.)*",\s*")((?:[^"\\]|\\.)*)("\s*\),?\s*)$')
    arquivos_alterados = 0
    total_linhas = 0

    for rs_file in sorted(lang_dir.glob("*.rs")):
        if rs_file.name == "mod.rs":
            continue
        original = _read_text(rs_file)
        linhas_novas: list[str] = []
        alterou_arquivo = False

        for line in original.splitlines(keepends=True):
            newline = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            raw = line[:-len(newline)] if newline else line
            match = entry_re.match(raw)
            if match:
                prefix, value, suffix = match.groups()
                if "http://" not in value and "https://" not in value and "RustDesk" in value:
                    new_value = value.replace("RustDesk Input", f"{app_name} Controle Remoto").replace("RustDesk", app_name)
                    if new_value != value:
                        raw = f"{prefix}{new_value}{suffix}"
                        alterou_arquivo = True
                        total_linhas += 1
            linhas_novas.append(raw + newline)

        if alterou_arquivo:
            _write_text(rs_file, "".join(arquivos := linhas_novas))
            arquivos_alterados += 1

    logger.info("Traduções src/lang/*.rs atualizadas (%d arquivo(s), %d texto(s)).", arquivos_alterados, total_linhas)


def apply_all(
    rustdesk_dir: Path,
    assets_dir: Path,
    app_name: str,
    strict_no_relay: bool = False,
    license_api_url: str = "",
    play_store_flavor: bool = False,
    app_version: str = "1.5.5",
    build_number: int = 0,
) -> None:
    """Executa todas as customizações na árvore do RustDesk sem gravar segredos em código-fonte."""
    if not rustdesk_dir.is_dir():
        raise BrandingError(f"Diretório do RustDesk não existe: {rustdesk_dir}")

    patch_hbb_config(rustdesk_dir / "libs/hbb_common/src/config.rs", app_name)
    patch_hbb_log_basename(rustdesk_dir / "libs/hbb_common/src/lib.rs", app_name)
    patch_hbb_websocket(rustdesk_dir / "libs/hbb_common/src/websocket.rs")
    patch_disable_upstream_update_check(rustdesk_dir / "src/common.rs")
    if strict_no_relay:
        patch_client_no_relay(rustdesk_dir / "src/client.rs")
    else:
        logger.info("src/client.rs mantido com P2P prioritário + fallback hbbr E2E.")
    install_zettiadesk_flutter_module(
        rustdesk_dir,
        license_api_url,
        play_store_flavor=play_store_flavor,
        app_version=app_version,
        build_number=build_number,
    )
    patch_flutter_theme(rustdesk_dir / "flutter/lib/common.dart")
    patch_flutter_session_hooks(rustdesk_dir)
    patch_flutter_ui(
        rustdesk_dir / "flutter/lib/desktop/pages/desktop_tab_page.dart",
        rustdesk_dir / "flutter/lib/desktop/pages/desktop_home_page.dart",
        rustdesk_dir / "flutter/lib/desktop/pages/connection_page.dart",
        app_name,
    )
    patch_desktop_install_page(
        rustdesk_dir / "flutter/lib/desktop/pages/install_page.dart",
    )
    patch_desktop_setting_page(
        rustdesk_dir / "flutter/lib/desktop/pages/desktop_setting_page.dart",
    )
    patch_desktop_server_page(
        rustdesk_dir / "flutter/lib/desktop/pages/server_page.dart",
    )
    patch_windows_branding_and_icons(rustdesk_dir, assets_dir, app_name)
    patch_linux_branding_and_deb(rustdesk_dir, app_name)
    patch_android_branding_and_icons(rustdesk_dir, assets_dir, app_name)
    patch_mobile_flutter_ui(rustdesk_dir, app_name)
    patch_rust_translations(rustdesk_dir, app_name)


def main() -> None:
    default_assets = Path(__file__).resolve().parent / "assets"
    parser = argparse.ArgumentParser(description="Aplica branding e regras P2P ZettiaDesk no RustDesk.")
    parser.add_argument("--rustdesk-dir", type=Path, required=True, help="Raiz do clone rustdesk/rustdesk")
    parser.add_argument("--assets-dir", type=Path, default=default_assets, help="Diretório com app_icon.ico e icon.svg")
    parser.add_argument(
        "--app-name",
        default=os.environ.get("ZETTIA_APP_NAME", DEFAULT_APP_NAME),
        help="Nome comercial do aplicativo",
    )
    parser.add_argument(
        "--license-api-url",
        default=os.environ.get("ZETTIA_LICENSE_API_URL", ""),
        help="Opcional: URL base da API de licenças (/desk/v1) injetada apenas no build oficial",
    )
    parser.add_argument(
        "--play-store-flavor",
        action="store_true",
        help="Compila em modo Google Play (oculta doação/checkout PIX externo no app)",
    )
    parser.add_argument(
        "--app-version",
        default=os.environ.get("ZETTIA_APP_VERSION", "1.5.5"),
        help="Versão base do app (ex.: 1.5.5) injetada em zettia_build_config.dart",
    )
    parser.add_argument(
        "--build-number",
        type=int,
        default=int(os.environ.get("ZETTIA_BUILD_NUMBER", "0") or "0"),
        help="Número sequencial de build (ex.: github.run_number) para aviso de atualização",
    )
    parser.add_argument(
        "--strict-no-relay",
        action="store_true",
        help="Opcional: bloqueia fallback para hbbr em request_relay",
    )
    args = parser.parse_args()
    apply_all(
        args.rustdesk_dir,
        args.assets_dir,
        args.app_name,
        strict_no_relay=args.strict_no_relay,
        license_api_url=args.license_api_url,
        play_store_flavor=args.play_store_flavor,
        app_version=args.app_version,
        build_number=args.build_number,
    )


if __name__ == "__main__":
    main()
