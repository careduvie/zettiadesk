// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
// Configuracao de build da API de licencas (injetada via ZETTIA_LICENSE_API_URL no CI).
// Quando vazia (ex.: forks self-hosted), o cliente opera livremente sem consultar servidor comercial.

const String kZettiaLicenseApiUrl = '__ZETTIA_LICENSE_API_URL__';
const bool kZettiaPlayStoreFlavor = __ZETTIA_PLAY_STORE_FLAVOR__;
const String kZettiaAppVersion = '__ZETTIA_APP_VERSION__';
const int kZettiaBuildNumber = __ZETTIA_BUILD_NUMBER__;
const String kZettiaVersionCheckUrl = 'https://desk.zettia.com.br/downloads/version.json';
const String kZettiaTermsUrl = 'https://desk.zettia.com.br/termos.html';
const String kZettiaPrivacyUrl = 'https://desk.zettia.com.br/privacidade.html';
const String kZettiaPortalUrl = 'https://desk.zettia.com.br/#planos';
const String kZettiaLgpdTermsVersion = '2026-12-v1';
