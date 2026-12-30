"""Testes unitários e de idempotência para apply_zettiadesk_branding.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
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
import 'package:flutter/material.dart';

class MyTheme {
  MyTheme._();
  static const Color grayBg = Color(0xFFEFEFF2);
  static const Color accent = Color(0xFF0071FF);
  static const Color accent50 = Color(0x770071FF);
  static const Color accent80 = Color(0xAA0071FF);
  static const Color idColor = Color(0xFF00B6F0);
  static const Color button = Color(0xFF2C8CFF);
}

connect(BuildContext context, String id) async {
  if (id == '') return;
  id = id.replaceAll(' ', '');
}
""",
    "flutter/android/app/build.gradle": """
android {
    namespace "com.carriez.flutter_hbb"
    defaultConfig {
        applicationId "com.carriez.flutter_hbb"
    }
}
""",
    "flutter/android/app/src/main/AndroidManifest.xml": """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.carriez.flutter_hbb">
    <application android:label="RustDesk">
        <service android:name=".InputService" android:label="RustDesk Input" />
        <activity android:name=".MainActivity">
            <intent-filter>
                <data android:scheme="rustdesk" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
    "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt": """package com.carriez.flutter_hbb

const val DEFAULT_NOTIFY_TITLE = "RustDesk"
class MainService {
    private fun initNotification() {
        val channelId = "RustDesk"
        val channelName = "RustDesk Service"
        val description = "RustDesk Service Channel"
    }
}
""",
    "libs/hbb_common/src/lib.rs": """
pub fn init_log(_is_async: bool, _name: &str) {
    logger_holder = x
        .log_to_file(FileSpec::default().directory(path))
        .write_mode(WriteMode::Direct);
}
""",
    "libs/hbb_common/src/websocket.rs": """
pub fn check_ws(endpoint: &str) -> String {
    let protocol = if is_domain {
        let api_server = Config::get_option("api-server");
        if api_server.starts_with("https") {
            "wss"
        } else {
            "ws"
        }
    } else {
        "ws"
    };
    format!("{}://{}", protocol, address)
}
""",
    "src/common.rs": """
#[tokio::main(flavor = "current_thread")]
pub async fn do_check_software_update() -> hbb_common::ResultType<()> {
    let (request, url) =
        hbb_common::version_check_request(hbb_common::VER_TYPE_RUSTDESK_CLIENT.to_string());
    Ok(())
}
""",
    "libs/portable/src/main.rs": """
const APP_PREFIX: &str = "rustdesk";
#[cfg(windows)]
const VERIFIED_UPDATE_FILE_PREFIX: &str = "rustdesk-verified-";
const APPNAME_RUNTIME_ENV_KEY: &str = "RUSTDESK_APPNAME";

fn execute(path: PathBuf, args: Vec<String>, _ui: bool) {
    let exe = std::env::current_exe().unwrap_or_default();
    let exe_name = exe.file_name().unwrap_or_default();
    let mut cmd = Command::new(path);
    cmd.env(APPNAME_RUNTIME_ENV_KEY, exe_name);
}
""",
    "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentLogs.kt": """package com.carriez.flutter_hbb

class DocumentLogs {
    fun openNext() {
        val name = "rustdesk-${System.currentTimeMillis()}-${UUID.randomUUID()}.txt"
    }
    companion object {
        private val LOG_NAME = Regex("rustdesk-[0-9]+-[0-9a-f-]{36}\\\\.txt")
    }
}
""",
    "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentTree.kt": """package com.carriez.flutter_hbb

class DocumentTree {
    fun tempName() {
            return ".rustdesk-${UUID.randomUUID()}.$purpose$extension"
    }
}
""",
    "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainActivity.kt": """package com.carriez.flutter_hbb

class MainActivity {
    fun tmpPrefixes() = listOf(
        ".rustdesk-import-",
        ".rustdesk-import-dir-",
        ".rustdesk-import-backup-",
    )
}
""",
    "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt": """package com.carriez.flutter_hbb

class BootReceiver {
    fun onReceive() {
            Toast.makeText(context, "RustDesk is Open", Toast.LENGTH_LONG).show()
    }
}
""",
    "flutter/android/app/src/main/res/values/strings.xml": """<resources>
    <string name="app_name">RustDesk</string>
    <string name="accessibility_service_description">Allow other devices to control your phone using virtual touch, when RustDesk screen sharing is established</string>
    <string name="foreground_service_special_use_subtype">Keeps the RustDesk remote desktop host available for authorized unattended connections.</string>
</resources>
""",
    "src/lang/pt_BR.rs": """lazy_static::lazy_static! {
pub static ref T: std::collections::HashMap<&'static str, &'static str> =
    [
        ("connecting_status", "Conectando à rede do RustDesk..."),
        ("android_input_permission_tip1", "Para que um dispositivo remoto controle seu dispositivo Android via mouse ou toque, você precisa permitir que o RustDesk use o serviço \\"Acessibilidade\\"."),
        ("android_input_permission_tip2", "Por favor vá para a próxima página de configuração do sistema, encontre e entre [Serviços Instalados], HABILITE o serviço [RustDesk Input]."),
        ("Keep RustDesk background service", "Manter o serviço do RustDesk executando em segundo plano"),
        ("Show RustDesk", "Exibir RustDesk"),
        ("doc_mac_permission", "https://rustdesk.com/docs/en/client/mac/#enable-permissions"),
    ].iter().cloned().collect();
}
""",
    "flutter/lib/mobile/pages/settings_page.dart": """
import 'package:flutter/material.dart';

const url = 'https://rustdesk.com/';

class _SettingsState {
  void load() {
    _hideServer =
        bind.mainGetBuildinOption(key: kOptionHideServerSetting) == 'Y';
  }
}

void showAbout(OverlayDialogManager dialogManager) {
  dialogManager.show((setState, close, context) {
    return CustomAlertDialog(title: Text('About RustDesk'));
  }, clickMaskDismiss: true, backDismiss: true);
}

Widget buildPrivacyTile() {
  return SettingsTile(
    title: Text(translate("Privacy Statement")),
    onPressed: (context) =>
        launchUrlString('https://rustdesk.com/privacy.html'),
    leading: Icon(Icons.privacy_tip),
  );
}
""",
    "flutter/lib/mobile/pages/server_page.dart": """
import 'package:flutter/material.dart';

class _PermissionCheckerState {
  void _pick() {
    Text(translate('RustDesk storage'));
  }

  Widget build(BuildContext context) {
    return Column(children: [
          PermissionRow(
              translate("Screen Capture"),
              serverModel.mediaOk,
              !serverModel.mediaOk &&
                      gFFI.userModel.userName.value.isEmpty &&
                      bind.mainGetLocalOption(key: "show-scam-warning") != "N"
                  ? () => showScamWarning(context, serverModel)
                  : serverModel.toggleService),
          PermissionRow(
            translate("Input Control"),
            serverModel.inputOk,
            serverModel.toggleInput,
          ),
    ]);
  }
}

class ServiceNotRunningNotification extends StatelessWidget {
  Widget build(BuildContext context) {
    return Column(children: [
            Text(translate("android_start_service_tip"),
                    style:
                        const TextStyle(fontSize: 12, color: MyTheme.darkGray))
                .marginOnly(bottom: 8),
            ElevatedButton.icon(
                icon: const Icon(Icons.play_arrow),
                onPressed: () {
                  if (gFFI.userModel.userName.value.isEmpty &&
                      bind.mainGetLocalOption(key: "show-scam-warning") !=
                          "N") {
                    showScamWarning(context, serverModel);
                  } else {
                    serverModel.toggleService();
                  }
                },
                label: Text(translate("Start service")))
    ]);
  }
}

void showScamWarning(BuildContext context, ServerModel serverModel) {}
""",
    "flutter/lib/models/server_model.dart": """
class ServerModel {
  toggleService() async {
    if (_isStart) {
      stopService();
    } else {
      if (isAndroid) {
        try {
          await AndroidDocuments.requireLogFolder();
          await showAndroidFileTransferSetup(gFFI);
        } catch (_) {
          debugPrint('Folder setup failed; continuing service startup');
        }
      }
      await checkRequestNotificationPermission();
      if (bind.mainGetLocalOption(key: kOptionDisableFloatingWindow) != 'Y') {
        await checkFloatingWindowPermission();
      }
      final res = await parent.target?.dialogManager
          .show<bool>((setState, close, context) {
        submit() => close(true);
        return CustomAlertDialog(
          content: Text(translate("android_service_will_start_tip")),
        );
      });
      if (res == true) {
        startService();
      }
    }
  }
}
""",
    "flutter/lib/mobile/pages/remote_page.dart": """
import 'package:flutter/material.dart';

class _RemotePageState {
  Future<void> dispose() async {
    removeSharedStates(widget.id);
    gFFI.chatModel.onVoiceCallClosed("End connection");
  }
}
""",
    "flutter/lib/mobile/pages/connection_page.dart": """
import 'package:flutter/material.dart';

class _ConnectionPageState {
  Widget build(BuildContext context) {
    return CustomScrollView(
      slivers: [
        SliverList(
            delegate: SliverChildListDelegate([
          if (!bind.isCustomClient() && !isIOS)
            Obx(() => _buildUpdateUI(stateGlobal.updateUrl.value)),
          _buildRemoteIDTextField(),
        ])),
      ],
    );
  }
}
""",
    "flutter/lib/desktop/pages/remote_tab_page.dart": """
import 'package:flutter/material.dart';

class _ConnectionTabPageState {
  void onRemoveId(String id) async {
    stateGlobal.relativeMouseModeState.remove(id);
  }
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
  void initState() {
    super.initState();
    _updateTimer = periodic_immediate(const Duration(seconds: 1), () async {
      await gFFI.serverModel.fetchID();
    });
  }
""",
    "flutter/lib/desktop/pages/server_page.dart": """
import 'package:flutter/material.dart';

class _ClientTabState {
  void initState() {
    super.initState();
    _timer = Timer.periodic(Duration(seconds: 1), (_) {
      if (client.authorized && !client.disconnected) {
        _time.value = _time.value + 1;
      }
    });
  }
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
    "flutter/lib/desktop/pages/install_page.dart": """
import 'package:flutter/material.dart';

Widget buildInstallAgreement() {
  return InkWell(
    onTap: () => launchUrlString(
        'https://rustdesk.com/privacy.html'),
    child: Tooltip(
      message: 'https://rustdesk.com/privacy.html',
      child: Text('EULA'),
    ),
  );
}
""",
    "flutter/lib/desktop/pages/desktop_setting_page.dart": """
import 'package:flutter/material.dart';

class _DesktopSettingPageState {
  void _tabs() {
    switch (tab) {
      case SettingsTabKey.account:
        settingTabs.add(
            _TabInfo(tab, 'Account', Icons.person_outline, Icons.person));
        break;
    }
  }
  List<Widget> _children() {
    switch (tab) {
      case SettingsTabKey.account:
        children.add(const _Account());
        break;
    }
  }
  Widget _links() {
    return Column(
      children: [
        InkWell(onTap: () {
          launchUrlString('https://rustdesk.com/privacy.html');
        }),
        InkWell(onTap: () {
          launchUrlString('https://rustdesk.com');
        }),
      ],
    );
  }
}
""",
    "flutter/windows/CMakeLists.txt": """
project(rustdesk LANGUAGES CXX)
set(BINARY_NAME "rustdesk")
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
    "libs/portable/src/ui.rs": """
const GIF_DATA: &[u8] = include_bytes!("./res/spin.gif");
const BG_COLOR: [u8; 3] = [90, 90, 120];
const BORDER_COLOR: [u8; 3] = [40, 40, 40];
""",
    "flutter/linux/CMakeLists.txt": """
set(BINARY_NAME "rustdesk")
set(APPLICATION_ID "com.carriez.flutter_hbb")
""",
    "flutter/linux/my_application.cc": """
static const char* kSideButtonChannelName = "org.rustdesk.rustdesk/side_buttons";
GdkPixbuf* icon = gtk_icon_theme_load_icon(theme, "rustdesk", icons[i], GTK_ICON_LOOKUP_NO_SVG, NULL);
if (use_header_bar) {
    gtk_header_bar_set_title(header_bar, "rustdesk");
    gtk_window_set_titlebar(window, GTK_WIDGET(header_bar));
} else {
    gtk_window_set_title(window, "rustdesk");
}
"org.rustdesk.rustdesk/host",
""",
    "libs/scrap/src/common/drmtap_dl.rs": """
impl DrmtapLib {
    fn load() -> Option<Self> {
        const INSTALLED: &str = "/usr/lib/rustdesk/libdrmtap.so.0";
    }
}
""",
    "res/rustdesk.desktop": "[Desktop Entry]\nName=RustDesk\nExec=rustdesk %u\nIcon=rustdesk\n",
    "res/rustdesk-link.desktop": "[Desktop Entry]\nName=RustDesk\nExec=rustdesk %u\nIcon=rustdesk\n",
    "res/rustdesk.service": "[Unit]\nDescription=RustDesk\n[Service]\nExecStart=/usr/bin/rustdesk --service\n",
    "res/DEBIAN/postinst": "#!/bin/bash\nln -f -s /usr/share/rustdesk/rustdesk /usr/bin/rustdesk\n",
    "res/DEBIAN/preinst": "#!/bin/bash\nservice rustdesk stop || true\n",
    "res/DEBIAN/prerm": "#!/bin/bash\nrm -f /usr/bin/rustdesk\n",
    "res/DEBIAN/postrm": "#!/bin/bash\nrm -rf /root/.config/rustdesk || true\n",
    "build.py": """
def generate_control_file(version):
    content = \"\"\"Package: rustdesk
Section: net
Priority: optional
Version: %s
Architecture: %s
Maintainer: rustdesk <info@rustdesk.com>
Homepage: https://rustdesk.com
Depends: libgtk-3-0
Recommends: libegl1
Conflicts: rustdesk-unattended-wayland
Replaces: rustdesk-unattended-wayland
Description: A remote control software.

\"\"\" % (version, get_deb_arch())

def stage_libdrmtap_into_deb(so_path):
    system2('mkdir -p tmpdeb/usr/lib/rustdesk')
    system2(f'cp "{so_path}" tmpdeb/usr/lib/rustdesk/')
    system2(f'ln -sf "{so_basename}" tmpdeb/usr/lib/rustdesk/libdrmtap.so.0')

def build_flutter_deb(version, features):
    if not skip_cargo:
        system2(f'cargo build --locked --features {features} --lib --release')
        ffi_bindgen_function_refactor()
    os.chdir('flutter')
    system2('flutter build linux --release')
    system2('mkdir -p tmpdeb/usr/bin/')
    system2('mkdir -p tmpdeb/usr/share/rustdesk')
    system2('mkdir -p tmpdeb/usr/share/rustdesk/files/systemd/')
    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/256x256/apps/')
    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/scalable/apps/')
    system2('mkdir -p tmpdeb/usr/share/applications/')
    system2('mkdir -p tmpdeb/usr/share/polkit-1/actions')
    system2('rm tmpdeb/usr/bin/rustdesk || true')
    system2(
        f'cp -r {flutter_build_dir}/* tmpdeb/usr/share/rustdesk/')
    system2(
        'cp ../res/rustdesk.service tmpdeb/usr/share/rustdesk/files/systemd/')
    system2(
        'cp ../res/128x128@2x.png tmpdeb/usr/share/icons/hicolor/256x256/apps/rustdesk.png')
    system2(
        'cp ../res/scalable.svg tmpdeb/usr/share/icons/hicolor/scalable/apps/rustdesk.svg')
    system2(
        'cp ../res/rustdesk.desktop tmpdeb/usr/share/applications/rustdesk.desktop')
    system2(
        'cp ../res/rustdesk-link.desktop tmpdeb/usr/share/applications/rustdesk-link.desktop')
    system2(
        "echo \\"#!/bin/sh\\" >> tmpdeb/usr/share/rustdesk/files/polkit && chmod a+x tmpdeb/usr/share/rustdesk/files/polkit")
    system2('mkdir -p tmpdeb/DEBIAN')
    generate_control_file(version)
    system2('cp -a ../res/DEBIAN/* tmpdeb/DEBIAN/')
    md5_file_folder("tmpdeb/")
    system2('dpkg-deb -b tmpdeb rustdesk.deb;')

    system2('/bin/rm -rf tmpdeb/')
    system2('/bin/rm -rf ../res/DEBIAN/control')
    os.rename('rustdesk.deb', '../rustdesk-%s.deb' % version)
    os.chdir("..")

DRMTAP_DLOPEN_MARKER = b'/usr/lib/rustdesk/libdrmtap.so.0'

def assert_staged_binary_is_drm():
    binaries = [p for p in glob.glob('tmpdeb/usr/share/rustdesk/lib/librustdesk.so')
                + glob.glob('tmpdeb/usr/share/rustdesk/rustdesk') if os.path.isfile(p)]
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
        (self.root / "libs/portable/src/res").mkdir(parents=True, exist_ok=True)
        (self.root / "res").mkdir(parents=True, exist_ok=True)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_applies_branding_and_is_idempotent(self) -> None:
        apply_all(self.root, self.assets_dir, "ZettiaDesk")

        config_txt = (self.root / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
        self.assertIn('option_env!("ZETTIA_RENDEZVOUS_SERVER")', config_txt)
        self.assertIn('option_env!("ZETTIA_RS_PUB_KEY")', config_txt)
        self.assertIn('custom_host.ends_with(".zettia.com.br")', config_txt)
        self.assertIn('"ZettiaDesk"', config_txt)
        self.assertNotIn("rs-ny.rustdesk.com", config_txt)
        self.assertNotIn("OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=", config_txt)

        ws_txt = (self.root / "libs/hbb_common/src/websocket.rs").read_text(encoding="utf-8")
        self.assertIn('let protocol = if is_domain { "wss" } else { "ws" };', ws_txt)
        self.assertNotIn('Config::get_option("api-server")', ws_txt)

        # Modo padrão mantém P2P prioritário + fallback hbbr E2E habilitado
        client_txt = (self.root / "src/client.rs").read_text(encoding="utf-8")
        self.assertNotIn("hbb_common::bail!", client_txt)

        common_txt = (self.root / "flutter/lib/common.dart").read_text(encoding="utf-8")
        self.assertIn("0xFF059669", common_txt)
        self.assertNotIn("0xFF0071FF", common_txt)
        self.assertNotIn("0xFF34D399", common_txt)

        tab_txt = (self.root / "flutter/lib/desktop/pages/desktop_tab_page.dart").read_text(encoding="utf-8")
        self.assertIn("offstage: true,", tab_txt)

        home_txt = (self.root / "flutter/lib/desktop/pages/desktop_home_page.dart").read_text(encoding="utf-8")
        self.assertNotIn("loadPowered(context)", home_txt)
        self.assertIn("ZettiaDesk • by Zettia", home_txt)
        self.assertIn("ZettiaLicenseFooterButton()", home_txt)
        self.assertNotIn("ZettiaNetworkModeButton()", home_txt)
        self.assertIn("ZettiaSupportFooterButton()", home_txt)
        self.assertIn("Sobre o ZettiaDesk", home_txt)
        self.assertIn("Carlos Eduardo Inácio Vieira", home_txt)
        self.assertIn("Antigravity (Google DeepMind)", home_txt)
        self.assertIn("GNU Affero General Public License v3.0", home_txt)
        self.assertIn("armazenamento próprio do cliente", home_txt)
        self.assertIn("https://github.com/careduvie/zettiadesk", home_txt)
        self.assertIn("bind.mainGotoInstall()", home_txt)
        self.assertIn("start_service(true)", home_txt)
        self.assertIn("bind.mainUpdateMe()", home_txt)
        self.assertIn("'Atualizar instalação'", home_txt)
        self.assertIn("zettiaLastVideoConnCount", home_txt)
        self.assertIn("video_conn_count", home_txt)
        self.assertIn("windowManager.minimize()", home_txt)

        desktop_srv_txt = (self.root / "flutter/lib/desktop/pages/server_page.dart").read_text(encoding="utf-8")
        self.assertIn("zettiaCmMinimized", desktop_srv_txt)
        self.assertIn("windowManager.minimize()", desktop_srv_txt)

        setting_txt = (self.root / "flutter/lib/desktop/pages/desktop_setting_page.dart").read_text(encoding="utf-8")
        self.assertIn("ZettiaAccountSettingsPage()", setting_txt)
        self.assertIn("'Licença'", setting_txt)
        self.assertNotIn("const _Account()", setting_txt)
        self.assertIn("https://desk.zettia.com.br/privacidade.html", setting_txt)
        self.assertIn("launchUrlString('https://desk.zettia.com.br');", setting_txt)
        self.assertNotIn("rustdesk.com", setting_txt)

        install_txt = (self.root / "flutter/lib/desktop/pages/install_page.dart").read_text(encoding="utf-8")
        self.assertIn("https://desk.zettia.com.br/termos.html", install_txt)
        self.assertNotIn("rustdesk.com/privacy.html", install_txt)

        common_rs_txt = (self.root / "src/common.rs").read_text(encoding="utf-8")
        self.assertIn("if !crate::get_app_name().is_empty()", common_rs_txt)
        self.assertIn("return Ok(());", common_rs_txt)

        widgets_txt = (self.root / "flutter/lib/zettiadesk/zettia_widgets.dart").read_text(encoding="utf-8")
        self.assertIn("class ZettiaPalette", widgets_txt)
        self.assertIn("0xFF047857", widgets_txt)
        self.assertIn("0xFFB45309", widgets_txt)
        self.assertNotIn("Colors.amber", widgets_txt)
        self.assertNotIn("Colors.redAccent", widgets_txt)
        self.assertIn("CPF ou CNPJ", widgets_txt)
        self.assertIn("conexões simultâneas ilimitadas", widgets_txt)
        self.assertIn("ZettiaLicenseFooterButton", widgets_txt)
        self.assertNotIn("ZettiaNetworkModeButton", widgets_txt)
        self.assertIn("ZettiaAccountSettingsPage", widgets_txt)
        svc_txt = (self.root / "flutter/lib/zettiadesk/zettia_license_service.dart").read_text(encoding="utf-8")
        self.assertIn("_restaurarP2pNaInicializacao", svc_txt)
        self.assertIn("_verificarFallbackFirewall", svc_txt)
        self.assertIn("_maxTentativasP2p = 3", svc_txt)
        self.assertIn("this.fallbackWssAtivo = true", svc_txt)
        self.assertIn("/public/infra", svc_txt)

        conn_txt = (self.root / "flutter/lib/desktop/pages/connection_page.dart").read_text(encoding="utf-8")
        self.assertNotIn("PeerTabPage()", conn_txt)
        self.assertIn("ZettiaRecentPeersPanel", conn_txt)

        self.assertIn("ZettiaLicenseService.instance.beforeConnect", common_txt)
        rtab_txt = (self.root / "flutter/lib/desktop/pages/remote_tab_page.dart").read_text(encoding="utf-8")
        self.assertIn("ZettiaLicenseService.instance.notifySessionClosedFromRemoteWindow", rtab_txt)

        build_cfg = (self.root / "flutter/lib/zettiadesk/zettia_build_config.dart").read_text(encoding="utf-8")
        self.assertIn("const String kZettiaLicenseApiUrl = '';", build_cfg)
        self.assertIn("const bool kZettiaPlayStoreFlavor = false;", build_cfg)
        for mod_file in ("zettia_storage.dart", "zettia_license_service.dart", "zettia_updater.dart", "zettia_widgets.dart"):
            self.assertTrue((self.root / "flutter/lib/zettiadesk" / mod_file).is_file())
        updater_txt = (self.root / "flutter/lib/zettiadesk/zettia_updater.dart").read_text(encoding="utf-8")
        self.assertIn("class ZettiaUpdater", updater_txt)
        self.assertIn("SHA256SUMS.txt", updater_txt)
        self.assertIn("'--update'", updater_txt)
        self.assertIn("'pkexec'", updater_txt)
        self.assertIn("_encodePsUtf16Le", updater_txt)
        self.assertIn("ZETTIA_PORTABLE_EXE", updater_txt)
        self.assertIn("MainWindowHandle -ne 0", updater_txt)

        gradle_txt = (self.root / "flutter/android/app/build.gradle").read_text(encoding="utf-8")
        self.assertIn('namespace "com.carriez.flutter_hbb"', gradle_txt)
        self.assertIn('applicationId "br.com.zettia.zettiadesk"', gradle_txt)

        manifest_txt = (self.root / "flutter/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        self.assertTrue(manifest_txt.startswith('<?xml version="1.0" encoding="utf-8"?>'))
        ET.fromstring(manifest_txt)
        self.assertIn('android:label="ZettiaDesk"', manifest_txt)
        self.assertIn('android:label="ZettiaDesk Controle Remoto"', manifest_txt)
        self.assertIn('<data android:scheme="zettiadesk" />', manifest_txt)
        self.assertTrue((self.root / "flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png").is_file())
        colors_xml = self.root / "flutter/android/app/src/main/res/values/zettiadesk_colors.xml"
        adaptive_xml = self.root / "flutter/android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"
        self.assertTrue(adaptive_xml.is_file())
        ET.fromstring(colors_xml.read_text(encoding="utf-8"))
        ET.fromstring(adaptive_xml.read_text(encoding="utf-8"))

        mob_settings = (self.root / "flutter/lib/mobile/pages/settings_page.dart").read_text(encoding="utf-8")
        self.assertIn("https://desk.zettia.com.br/", mob_settings)
        self.assertIn("https://desk.zettia.com.br/privacidade.html", mob_settings)
        self.assertNotIn("rustdesk.com/privacy.html", mob_settings)
        self.assertIn("Carlos Eduardo Inácio Vieira", mob_settings)
        self.assertIn("Antigravity (Google DeepMind)", mob_settings)
        self.assertIn("_hideServer = true;", mob_settings)
        self.assertIn("Sobre o ZettiaDesk", mob_settings)
        self.assertNotIn("Modo Firewall 443", mob_settings)

        mob_server = (self.root / "flutter/lib/mobile/pages/server_page.dart").read_text(encoding="utf-8")
        self.assertIn("showZettiaAccessibilityDisclosure", mob_server)
        self.assertIn("Iniciar serviço e gerar ID", mob_server)
        self.assertIn("Armazenamento interno do ZettiaDesk", mob_server)
        self.assertNotIn("showScamWarning(context, serverModel)", mob_server)
        self.assertNotIn("RustDesk storage", mob_server)

        srv_model = (self.root / "flutter/lib/models/server_model.dart").read_text(encoding="utf-8")
        self.assertIn("AndroidDocuments.workspace(share: true)", srv_model)
        self.assertNotIn("requireLogFolder", srv_model)
        self.assertNotIn("showAndroidFileTransferSetup", srv_model)
        self.assertNotIn("checkFloatingWindowPermission", srv_model)

        mob_remote = (self.root / "flutter/lib/mobile/pages/remote_page.dart").read_text(encoding="utf-8")
        self.assertIn("ZettiaLicenseService.instance.encerrarSessaoImediata(widget.id)", mob_remote)

        mob_conn = (self.root / "flutter/lib/mobile/pages/connection_page.dart").read_text(encoding="utf-8")
        self.assertIn("ZettiaUpdateBanner()", mob_conn)
        self.assertIn("ZettiaPalette.of(context)", mob_conn)
        self.assertNotIn("Colors.amber", mob_conn)
        self.assertIn("Receber acesso pelo PC", mob_conn)
        self.assertIn("Gerar ID", mob_conn)
        self.assertIn("ID deste aparelho (acesso pelo PC)", mob_conn)
        self.assertIn("Ativar controle", mob_conn)
        self.assertIn("showZettiaAccessibilityDisclosure", mob_conn)
        self.assertIn("sm.toggleInput()", mob_conn)
        self.assertNotIn("_buildUpdateUI", mob_conn)

        main_srv = (self.root / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt").read_text(encoding="utf-8")
        self.assertIn("package com.carriez.flutter_hbb", main_srv)
        self.assertIn('DEFAULT_NOTIFY_TITLE = "ZettiaDesk"', main_srv)
        self.assertIn('Serviço ZettiaDesk', main_srv)
        self.assertIn('Canal do serviço ZettiaDesk', main_srv)
        self.assertNotIn('"RustDesk"', main_srv)

        boot_rec = (self.root / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt").read_text(encoding="utf-8")
        self.assertIn("ZettiaDesk está ativo", boot_rec)
        self.assertNotIn("RustDesk is Open", boot_rec)

        hbb_lib = (self.root / "libs/hbb_common/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn(".basename(config::APP_NAME.read().unwrap().to_lowercase())", hbb_lib)

        port_main = (self.root / "libs/portable/src/main.rs").read_text(encoding="utf-8")
        self.assertIn('const APP_PREFIX: &str = "zettiadesk";', port_main)
        self.assertIn('const VERIFIED_UPDATE_FILE_PREFIX: &str = "zettiadesk-verified-";', port_main)
        self.assertIn('const APPNAME_RUNTIME_ENV_KEY: &str = "RUSTDESK_APPNAME";', port_main)
        self.assertIn('cmd.env("ZETTIA_PORTABLE_EXE", &exe);', port_main)

        doc_logs = (self.root / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentLogs.kt").read_text(encoding="utf-8")
        self.assertIn('val name = "zettiadesk-${System.currentTimeMillis()}-${UUID.randomUUID()}.txt"', doc_logs)
        self.assertIn('Regex("zettiadesk-[0-9]+-[0-9a-f-]{36}\\\\.txt")', doc_logs)
        self.assertNotIn('"rustdesk-', doc_logs)

        doc_tree = (self.root / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/DocumentTree.kt").read_text(encoding="utf-8")
        self.assertIn('return ".zettiadesk-${UUID.randomUUID()}.$purpose$extension"', doc_tree)
        self.assertNotIn(".rustdesk-", doc_tree)

        main_act = (self.root / "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainActivity.kt").read_text(encoding="utf-8")
        self.assertIn('".zettiadesk-import-"', main_act)
        self.assertIn('".zettiadesk-import-dir-"', main_act)
        self.assertIn('".zettiadesk-import-backup-"', main_act)
        self.assertNotIn(".rustdesk-import-", main_act)

        strings_txt = (self.root / "flutter/android/app/src/main/res/values/strings.xml").read_text(encoding="utf-8")
        ET.fromstring(strings_txt)
        self.assertIn("<string name=\"app_name\">ZettiaDesk</string>", strings_txt)
        self.assertNotIn("RustDesk", strings_txt)

        pt_br = (self.root / "src/lang/pt_BR.rs").read_text(encoding="utf-8")
        self.assertIn('("Show RustDesk", "Exibir ZettiaDesk")', pt_br)
        self.assertIn('("Keep RustDesk background service", "Manter o serviço do ZettiaDesk executando em segundo plano")', pt_br)
        self.assertIn("[ZettiaDesk Controle Remoto]", pt_br)
        self.assertIn("https://rustdesk.com/docs/en/client/mac/#enable-permissions", pt_br)

        win_cmake = (self.root / "flutter/windows/CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn('project(zettiadesk LANGUAGES CXX)', win_cmake)
        self.assertIn('set(BINARY_NAME "zettiadesk")', win_cmake)

        ui_rs = (self.root / "libs/portable/src/ui.rs").read_text(encoding="utf-8")
        self.assertIn("[15, 23, 42]", ui_rs)
        self.assertIn("[16, 185, 129]", ui_rs)
        self.assertTrue((self.root / "libs/portable/src/res/label.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

        linux_cmake = (self.root / "flutter/linux/CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn('set(BINARY_NAME "zettiadesk")', linux_cmake)
        self.assertIn('set(APPLICATION_ID "br.com.zettia.zettiadesk")', linux_cmake)

        my_app = (self.root / "flutter/linux/my_application.cc").read_text(encoding="utf-8")
        self.assertIn('gtk_icon_theme_load_icon(theme, "zettiadesk",', my_app)
        self.assertIn('gtk_header_bar_set_title(header_bar, "ZettiaDesk");', my_app)
        self.assertIn('gtk_window_set_title(window, "ZettiaDesk");', my_app)
        self.assertIn("org.rustdesk.rustdesk/side_buttons", my_app)
        self.assertIn("org.rustdesk.rustdesk/host", my_app)

        drmtap_txt = (self.root / "libs/scrap/src/common/drmtap_dl.rs").read_text(encoding="utf-8")
        self.assertIn('/usr/lib/zettiadesk/libdrmtap.so.0', drmtap_txt)

        desktop_txt = (self.root / "res/rustdesk.desktop").read_text(encoding="utf-8")
        self.assertIn("Name=ZettiaDesk", desktop_txt)
        self.assertIn("Exec=zettiadesk %u", desktop_txt)
        self.assertIn("Icon=zettiadesk", desktop_txt)

        self.assertTrue((self.root / "res/zettiadesk.service").is_file())
        self.assertIn("/usr/bin/zettiadesk", (self.root / "res/DEBIAN/postinst").read_text(encoding="utf-8"))
        self.assertIn("gtk-update-icon-cache", (self.root / "res/DEBIAN/postinst").read_text(encoding="utf-8"))

        build_txt = (self.root / "build.py").read_text(encoding="utf-8")
        self.assertIn("Package: zettiadesk", build_txt)
        self.assertIn("tmpdeb/usr/share/zettiadesk", build_txt)
        self.assertIn("tmpdeb/usr/lib/zettiadesk", build_txt)
        self.assertIn("librustdesk.so", build_txt)
        self.assertIn("dpkg-deb -Zxz -b tmpdeb zettiadesk.deb;", build_txt)
        self.assertIn("os.rename('zettiadesk.deb', '../zettiadesk.deb')", build_txt)

        self.assertTrue((self.root / "res/icon.ico").is_file())
        self.assertTrue((self.root / "flutter/windows/runner/resources/app_icon.ico").is_file())
        self.assertTrue((self.root / "flutter/assets/icon.svg").is_file())
        for png_name in ("32x32.png", "64x64.png", "128x128.png", "128x128@2x.png", "icon.png", "mac-icon.png"):
            png_file = self.root / "res" / png_name
            self.assertTrue(png_file.is_file(), f"PNG ausente: {png_name}")
            self.assertTrue(png_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

        # Verifica idempotência executando uma segunda vez
        snapshot_before = {
            rel: (self.root / rel).read_text(encoding="utf-8") for rel in FIXTURES
        }
        apply_all(self.root, self.assets_dir, "ZettiaDesk")
        snapshot_after = {
            rel: (self.root / rel).read_text(encoding="utf-8") for rel in FIXTURES
        }
        self.assertEqual(snapshot_before, snapshot_after)

    def test_license_api_url_injection_in_build(self) -> None:
        apply_all(
            self.root,
            self.assets_dir,
            "ZettiaDesk",
            license_api_url="https://licencas.zettia.com.br/desk/v1/",
            play_store_flavor=True,
            app_version="1.5.5",
            build_number=42,
        )
        build_cfg = (self.root / "flutter/lib/zettiadesk/zettia_build_config.dart").read_text(encoding="utf-8")
        self.assertIn("const String kZettiaLicenseApiUrl = 'https://licencas.zettia.com.br/desk/v1';", build_cfg)
        self.assertIn("const bool kZettiaPlayStoreFlavor = true;", build_cfg)
        self.assertIn("const String kZettiaAppVersion = '1.5.5';", build_cfg)
        self.assertIn("const int kZettiaBuildNumber = 42;", build_cfg)
        self.assertIn("const String kZettiaVersionCheckUrl = 'https://desk.zettia.com.br/downloads/version.json';", build_cfg)
        widgets_txt = (self.root / "flutter/lib/zettiadesk/zettia_widgets.dart").read_text(encoding="utf-8")
        self.assertIn("class ZettiaUpdateBanner", widgets_txt)

    def test_strict_no_relay_optional_mode(self) -> None:
        apply_all(self.root, self.assets_dir, "ZettiaDesk", strict_no_relay=True)
        client_txt = (self.root / "src/client.rs").read_text(encoding="utf-8")
        self.assertIn("hbb_common::bail!", client_txt)
        self.assertIn("CGNAT", client_txt)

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
