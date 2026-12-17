"""Testes unitários e de idempotência para apply_zettiadesk_branding.py."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

CUSTOMIZER_DIR = Path(__file__).resolve().parents[1]
if str(CUSTOMIZER_DIR) not in sys.path:
    sys.path.insert(0, str(CUSTOMIZER_DIR))

from apply_zettiadesk_branding import BrandingError, apply_all  # noqa: E402

FIXTURES = {
    "libs/hbb_common/src/config.rs": """
lazy_static::lazy_static! {
    pub static ref PROD_RENDEZVOUS_SERVER: RwLock<String> = RwLock::new("".to_owned());
    pub static ref EXE_RENDEZVOUS_SERVER: RwLock<String> = Default::default();
    pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());
}
pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];
pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";
pub const RENDEZVOUS_PORT: i32 = 21116;

impl Config {
    pub fn get_rendezvous_server() -> String {
        let mut rendezvous_server = EXE_RENDEZVOUS_SERVER.read().unwrap().clone();
        rendezvous_server
    }

    pub fn get_rendezvous_servers() -> Vec<String> {
        return RENDEZVOUS_SERVERS.iter().map(|x| x.to_string()).collect();
    }
}
""",
    "src/client.rs": """
    async fn request_relay(
        peer: &str,
        relay_server: String,
        rendezvous_server: &str,
        secure: bool,
        key: &str,
        token: &str,
        conn_type: ConnType,
        switch_code: &str,
    ) -> ResultType<Stream> {
        let mut succeed = false;
        Ok(())
    }
""",
    "flutter/lib/common.dart": """
class MyTheme {
  MyTheme._();
  static const Color grayBg = Color(0xFFEFEFF2);
  static const Color accent = Color(0xFF0071FF);
  static const Color accent50 = Color(0x770071FF);
  static const Color accent80 = Color(0xAA0071FF);
  static const Color idColor = Color(0xFF00B6F0);
  static const Color button = Color(0xFF2C8CFF);
}
""",
    "flutter/lib/desktop/pages/desktop_tab_page.dart": """
              body: DesktopTab(
                controller: tabController,
                tail: Offstage(
                  offstage: bind.isIncomingOnly() || bind.isDisableSettings(),
                  child: ActionIcon(
                    message: 'Settings',
                    icon: IconFont.menu,
                    onTap: DesktopTabPage.onAddSetting,
                    isClose: false,
                  ),
                ),
              )
""",
    "flutter/lib/desktop/pages/desktop_home_page.dart": """
      if (bind.isCustomClient())
        Align(
          alignment: Alignment.center,
          child: loadPowered(context),
        ),
      Column(
        children: [
          SingleChildScrollView(),
          Expanded(child: Container())
        ],
      )
  Widget buildPopupMenu(BuildContext context) {
    return InkWell();
  }
  Widget buildHelpCards(String updateUrl) {
    return Offstage();
  }
""",
    "flutter/lib/desktop/pages/connection_page.dart": """
            Row(
              children: [
                Flexible(child: _buildRemoteIDTextField(context)),
              ],
            ).marginOnly(top: 22),
            SizedBox(height: 12),
            Divider().paddingOnly(right: 12),
            Expanded(child: PeerTabPage()),
""",
    "flutter/windows/runner/Runner.rc": """
            VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"
            VALUE "InternalName", "rustdesk" "\\0"
            VALUE "OriginalFilename", "rustdesk.exe" "\\0"
            VALUE "ProductName", "RustDesk" "\\0"
""",
    "flutter/windows/runner/main.cpp": """
  std::wstring app_name = L"RustDesk";
""",
    "libs/portable/Cargo.toml": """
[package]
name = "rustdesk-portable-packer"
description = "RustDesk Remote Desktop"
[package.metadata.winres]
ProductName = "RustDesk"
OriginalFilename = "rustdesk.exe"
FileDescription = "RustDesk Remote Desktop"
""",
}


class TestApplyZettiaDeskBranding(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp_dir.name) / "rustdesk"
        self.assets_dir = CUSTOMIZER_DIR / "assets"
        for rel_path, content in FIXTURES.items():
            full_path = self.root / rel_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding="utf-8")
        (self.root / "flutter/assets").mkdir(parents=True, exist_ok=True)
        (self.root / "res").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_applies_branding_and_is_idempotent(self) -> None:
        apply_all(self.root, self.assets_dir, "ZettiaDesk")

        config_txt = (self.root / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
        self.assertIn('option_env!("ZETTIA_RENDEZVOUS_SERVER")', config_txt)
        self.assertIn('option_env!("ZETTIA_RS_PUB_KEY")', config_txt)
        self.assertIn('"ZettiaDesk"', config_txt)
        self.assertNotIn("rs-ny.rustdesk.com", config_txt)
        self.assertNotIn("OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=", config_txt)

        client_txt = (self.root / "src/client.rs").read_text(encoding="utf-8")
        self.assertIn("hbb_common::bail!", client_txt)
        self.assertIn("CGNAT", client_txt)

        common_txt = (self.root / "flutter/lib/common.dart").read_text(encoding="utf-8")
        self.assertIn("0xFF10B981", common_txt)
        self.assertNotIn("0xFF0071FF", common_txt)

        tab_txt = (self.root / "flutter/lib/desktop/pages/desktop_tab_page.dart").read_text(encoding="utf-8")
        self.assertIn("offstage: true,", tab_txt)

        home_txt = (self.root / "flutter/lib/desktop/pages/desktop_home_page.dart").read_text(encoding="utf-8")
        self.assertNotIn("loadPowered(context)", home_txt)
        self.assertIn("ZettiaDesk • by Zettia", home_txt)
        self.assertIn("Sobre o ZettiaDesk", home_txt)
        self.assertIn("GNU Affero General Public License v3.0", home_txt)
        self.assertIn("https://github.com/careduvie/zettiadesk", home_txt)

        conn_txt = (self.root / "flutter/lib/desktop/pages/connection_page.dart").read_text(encoding="utf-8")
        self.assertNotIn("PeerTabPage()", conn_txt)
        self.assertIn("ZettiaDesk", conn_txt)

        self.assertTrue((self.root / "res/icon.ico").is_file())
        self.assertTrue((self.root / "flutter/windows/runner/resources/app_icon.ico").is_file())
        self.assertTrue((self.root / "flutter/assets/icon.svg").is_file())

        # Verifica idempotência executando uma segunda vez
        snapshot_before = {
            rel: (self.root / rel).read_text(encoding="utf-8") for rel in FIXTURES
        }
        apply_all(self.root, self.assets_dir, "ZettiaDesk")
        snapshot_after = {
            rel: (self.root / rel).read_text(encoding="utf-8") for rel in FIXTURES
        }
        self.assertEqual(snapshot_before, snapshot_after)

    def test_fails_loudly_when_anchor_missing(self) -> None:
        config_path = self.root / "libs/hbb_common/src/config.rs"
        config_path.write_text("// arquivo modificado sem âncora", encoding="utf-8")
        with self.assertRaises(BrandingError):
            apply_all(
                self.root,
                self.assets_dir,
                "ZettiaDesk",
            )


if __name__ == "__main__":
    unittest.main()
