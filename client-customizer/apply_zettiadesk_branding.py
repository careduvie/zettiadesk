"""Aplica identidade visual, configuração P2P zero-config e UI minimalista ao código do RustDesk 1.5.5."""

from __future__ import annotations

import argparse
import logging
import os
import re
import shutil
from pathlib import Path

DEFAULT_APP_NAME = "ZettiaDesk"
ZETTIA_BRAND_MARKER = "// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0"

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


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _replace_once(content: str, pattern: str, replacement: str, label: str, flags: int = 0) -> str:
    if ZETTIA_BRAND_MARKER in replacement and replacement.strip() in content:
        return content
    new_content, count = re.subn(pattern, replacement, content, count=1, flags=flags)
    if count != 1:
        raise BrandingError(f"Âncora '{label}' não encontrada ou ambígua (ocorrências={count}).")
    return new_content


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
            "        let forced = PROD_RENDEZVOUS_SERVER.read().unwrap().clone();\n"
            "        if !forced.is_empty() {\n"
            "            return vec![forced];\n"
            "        }\n"
        ),
        "get_rendezvous_servers",
    )

    _write_text(config_path, content)
    logger.info("config.rs atualizado com injeção por option_env!() e branding '%s'.", app_name)


def patch_client_no_relay(client_path: Path) -> None:
    """Bloqueia fallback para relay (hbbr :21117) retornando mensagem amigável em PT-BR."""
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
    logger.info("src/client.rs atualizado: fallback para relay desativado.")


def patch_flutter_theme(common_dart_path: Path) -> None:
    """Aplica a paleta oficial Emerald/Slate da Zettia em flutter/lib/common.dart."""
    content = _read_text(common_dart_path)

    if ZETTIA_BRAND_MARKER in content:
        logger.info("flutter/lib/common.dart já possui tema Zettia (idempotente).")
        return

    replacements = [
        (r"static const Color accent = Color\(0xFF0071FF\);", f"{ZETTIA_BRAND_MARKER}\n  static const Color accent = Color(0xFF10B981);", "MyTheme.accent"),
        (r"static const Color accent50 = Color\(0x770071FF\);", "static const Color accent50 = Color(0x7710B981);", "MyTheme.accent50"),
        (r"static const Color accent80 = Color\(0xAA0071FF\);", "static const Color accent80 = Color(0xAA10B981);", "MyTheme.accent80"),
        (r"static const Color idColor = Color\(0xFF00B6F0\);", "static const Color idColor = Color(0xFF34D399);", "MyTheme.idColor"),
        (r"static const Color button = Color\(0xFF2C8CFF\);", "static const Color button = Color(0xFF10B981);", "MyTheme.button"),
    ]
    for pattern, repl, label in replacements:
        content = _replace_once(content, pattern, repl, label)

    _write_text(common_dart_path, content)
    logger.info("Paleta de cores Zettia (#10B981) aplicada em flutter/lib/common.dart.")


def patch_flutter_ui(
    tab_page_path: Path,
    home_page_path: Path,
    connection_page_path: Path,
    app_name: str,
) -> None:
    """Simplifica a interface desktop mantendo apenas ID, senha e conexão direta."""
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
        home_content = _replace_once(
            home_content,
            r"child:\s*loadPowered\(context\),",
            (
                "child: Padding(\n"
                "            padding: const EdgeInsets.only(top: 12, bottom: 2),\n"
                "            child: InkWell(\n"
                "              onTap: () => launchUrl(Uri.parse('https://desk.zettia.com.br')),\n"
                "              child: const Text(\n"
                f"                '{app_name} • by Zettia',\n"
                "                style: TextStyle(\n"
                "                  fontSize: 12,\n"
                "                  fontWeight: FontWeight.w600,\n"
                "                  color: Color(0xFF10B981),\n"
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
            "                  padding: const EdgeInsets.only(bottom: 10, left: 12, right: 12),\n"
            "                  child: InkWell(\n"
            "                    borderRadius: BorderRadius.circular(8),\n"
            "                    onTap: () {\n"
            "                      showDialog<void>(\n"
            "                        context: context,\n"
            "                        builder: (ctx) => AlertDialog(\n"
            f"                          title: const Text('Sobre o {app_name}'),\n"
            "                          content: const SingleChildScrollView(\n"
            "                            child: Column(\n"
            "                              mainAxisSize: MainAxisSize.min,\n"
            "                              crossAxisAlignment: CrossAxisAlignment.start,\n"
            "                              children: [\n"
            f"                                Text('{app_name} • Acesso Remoto P2P Criptografado', style: TextStyle(fontWeight: FontWeight.w600)),\n"
            "                                SizedBox(height: 8),\n"
            "                                Text('Mantido pela Zettia (desk.zettia.com.br). Conexão direta Peer-to-Peer com criptografia ponta a ponta (Curve25519 / NaCl).'),\n"
            "                                SizedBox(height: 12),\n"
            "                                Text('Software Livre & Atribuição (GNU AGPL-3.0)', style: TextStyle(fontWeight: FontWeight.w600)),\n"
            "                                SizedBox(height: 6),\n"
            f"                                Text('O {app_name} é derivado do projeto de código aberto RustDesk (Copyright © Purslane Tech Pte. Ltd. e contribuidores), licenciado sob a GNU Affero General Public License v3.0 (AGPL-3.0). Não há afiliação oficial ou endosso da marca RustDesk.'),\n"
            "                              ],\n"
            "                            ),\n"
            "                          ),\n"
            "                          actions: [\n"
            "                            TextButton(\n"
            "                              onPressed: () => launchUrl(Uri.parse('https://github.com/careduvie/zettiadesk')),\n"
            "                              child: const Text('Código-Fonte (GitHub)'),\n"
            "                            ),\n"
            "                            TextButton(\n"
            "                              onPressed: () => launchUrl(Uri.parse('https://desk.zettia.com.br/LICENSE-AGPL-3.0.txt')),\n"
            "                              child: const Text('Licença AGPL-3.0'),\n"
            "                            ),\n"
            "                            TextButton(\n"
            "                              onPressed: () => Navigator.of(ctx).pop(),\n"
            "                              child: const Text('Fechar'),\n"
            "                            ),\n"
            "                          ],\n"
            "                        ),\n"
            "                      );\n"
            "                    },\n"
            "                    child: Padding(\n"
            "                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),\n"
            "                      child: Row(\n"
            "                        mainAxisAlignment: MainAxisAlignment.center,\n"
            "                        mainAxisSize: MainAxisSize.min,\n"
            "                        children: [\n"
            "                          Icon(Icons.info_outline, size: 15, color: Colors.grey.withOpacity(0.85)),\n"
            "                          const SizedBox(width: 6),\n"
            f"                          Text('Sobre o {app_name}', style: TextStyle(fontSize: 12, color: Colors.grey.withOpacity(0.85))),\n"
            "                        ],\n"
            "                      ),\n"
            "                    ),\n"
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
            f"\\1    {ZETTIA_BRAND_MARKER}\n    return const SizedBox.shrink();\n",
            "DesktopHomePage.buildHelpCards",
        )
        _write_text(home_page_path, home_content)
        logger.info("Marca ZettiaDesk, diálogo Sobre (AGPL-3.0) e simplificação aplicados em desktop_home_page.dart.")

    conn_content = _read_text(connection_page_path)
    if ZETTIA_BRAND_MARKER not in conn_content:
        p2p_panel = (
            f"{ZETTIA_BRAND_MARKER}\n"
            "            Expanded(\n"
            "              child: Center(\n"
            "                child: Container(\n"
            "                  constraints: const BoxConstraints(maxWidth: 420),\n"
            "                  padding: const EdgeInsets.all(24),\n"
            "                  decoration: BoxDecoration(\n"
            "                    color: const Color(0x1410B981),\n"
            "                    borderRadius: BorderRadius.circular(16),\n"
            "                    border: Border.all(color: const Color(0x4010B981)),\n"
            "                  ),\n"
            "                  child: const Column(\n"
            "                    mainAxisSize: MainAxisSize.min,\n"
            "                    children: [\n"
            "                      Icon(Icons.shield_outlined, size: 42, color: Color(0xFF10B981)),\n"
            "                      SizedBox(height: 12),\n"
            f"                      Text('{app_name} • Conexão Direta P2P', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),\n"
            "                      SizedBox(height: 8),\n"
            "                      Text(\n"
            "                        'Digite o ID do computador parceiro acima para iniciar uma sessão criptografada de ponta a ponta.',\n"
            "                        textAlign: TextAlign.center,\n"
            "                        style: TextStyle(fontSize: 13),\n"
            "                      ),\n"
            "                    ],\n"
            "                  ),\n"
            "                ),\n"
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
        logger.info("Abas complexas removidas em connection_page.dart.")


def patch_windows_branding_and_icons(
    rustdesk_dir: Path,
    assets_dir: Path,
    app_name: str,
) -> None:
    """Atualiza metadados Win32, título da janela e substitui ícones do cliente e empacotador."""
    runner_rc = rustdesk_dir / "flutter/windows/runner/Runner.rc"
    runner_content = _read_text(runner_rc)
    if ZETTIA_BRAND_MARKER not in runner_content:
        runner_content = runner_content.replace(
            '"RustDesk Remote Desktop"', f'"{app_name} Acesso Remoto P2P"'
        ).replace(
            '"InternalName", "rustdesk"', f'"InternalName", "{app_name.lower()}"'
        ).replace(
            '"OriginalFilename", "rustdesk.exe"', f'"OriginalFilename", "{app_name.lower()}.exe"'
        ).replace(
            '"ProductName", "RustDesk"', f'"ProductName", "{app_name}"'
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
    toml_content = toml_content.replace(
        'description = "RustDesk Remote Desktop"',
        f'description = "{app_name} Acesso Remoto P2P"',
    ).replace(
        'ProductName = "RustDesk"',
        f'ProductName = "{app_name}"',
    ).replace(
        'OriginalFilename = "rustdesk.exe"',
        f'OriginalFilename = "{app_name.lower()}.exe"',
    ).replace(
        'FileDescription = "RustDesk Remote Desktop"',
        f'FileDescription = "{app_name} Acesso Remoto P2P"',
    )
    _write_text(portable_toml, toml_content)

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

    if svg_src.is_file():
        svg_targets = [
            rustdesk_dir / "flutter/assets/icon.svg",
            rustdesk_dir / "res/icon.svg",
            rustdesk_dir / "res/scalable.svg",
        ]
        for target in svg_targets:
            if target.parent.is_dir():
                shutil.copy2(svg_src, target)

    logger.info("Metadados Win32 e ícones aplicados com sucesso.")


def apply_all(rustdesk_dir: Path, assets_dir: Path, app_name: str) -> None:
    """Executa todas as customizações na árvore do RustDesk sem gravar segredos em código-fonte."""
    if not rustdesk_dir.is_dir():
        raise BrandingError(f"Diretório do RustDesk não existe: {rustdesk_dir}")

    patch_hbb_config(rustdesk_dir / "libs/hbb_common/src/config.rs", app_name)
    patch_client_no_relay(rustdesk_dir / "src/client.rs")
    patch_flutter_theme(rustdesk_dir / "flutter/lib/common.dart")
    patch_flutter_ui(
        rustdesk_dir / "flutter/lib/desktop/pages/desktop_tab_page.dart",
        rustdesk_dir / "flutter/lib/desktop/pages/desktop_home_page.dart",
        rustdesk_dir / "flutter/lib/desktop/pages/connection_page.dart",
        app_name,
    )
    patch_windows_branding_and_icons(rustdesk_dir, assets_dir, app_name)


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
    args = parser.parse_args()
    apply_all(args.rustdesk_dir, args.assets_dir, args.app_name)


if __name__ == "__main__":
    main()
