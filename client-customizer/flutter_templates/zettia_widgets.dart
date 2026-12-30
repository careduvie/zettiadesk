// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import 'zettia_build_config.dart';
import 'zettia_license_service.dart';
import 'zettia_storage.dart';
import 'zettia_updater.dart';

/// Paleta semântica adaptativa (WCAG AA) para Tema Claro e Tema Escuro no ZettiaDesk.
class ZettiaPalette {
  final bool isDark;
  final Color accent;
  final Color accentText;
  final Color accentSurface;
  final Color accentBorder;
  final Color warning;
  final Color warningSurface;
  final Color warningBorder;
  final Color danger;
  final Color dangerSurface;
  final Color surfaceCard;
  final Color surfaceBorder;
  final Color textPrimary;
  final Color textMuted;
  final Color onAccent;

  const ZettiaPalette._({
    required this.isDark,
    required this.accent,
    required this.accentText,
    required this.accentSurface,
    required this.accentBorder,
    required this.warning,
    required this.warningSurface,
    required this.warningBorder,
    required this.danger,
    required this.dangerSurface,
    required this.surfaceCard,
    required this.surfaceBorder,
    required this.textPrimary,
    required this.textMuted,
    required this.onAccent,
  });

  static const ZettiaPalette light = ZettiaPalette._(
    isDark: false,
    accent: Color(0xFF059669),
    accentText: Color(0xFF047857),
    accentSurface: Color(0xFFECFDF5),
    accentBorder: Color(0xFFA7F3D0),
    warning: Color(0xFFB45309),
    warningSurface: Color(0xFFFFFBEB),
    warningBorder: Color(0xFFFCD34D),
    danger: Color(0xFFDC2626),
    dangerSurface: Color(0xFFFEF2F2),
    surfaceCard: Color(0xFFF8FAFC),
    surfaceBorder: Color(0xFFCBD5E1),
    textPrimary: Color(0xFF0F172A),
    textMuted: Color(0xFF475569),
    onAccent: Colors.white,
  );

  static const ZettiaPalette dark = ZettiaPalette._(
    isDark: true,
    accent: Color(0xFF10B981),
    accentText: Color(0xFF34D399),
    accentSurface: Color(0x1F10B981),
    accentBorder: Color(0x6610B981),
    warning: Color(0xFFFBBF24),
    warningSurface: Color(0x26F59E0B),
    warningBorder: Color(0x77F59E0B),
    danger: Color(0xFFF87171),
    dangerSurface: Color(0x26EF4444),
    surfaceCard: Color(0xFF1E293B),
    surfaceBorder: Color(0x33CBD5E1),
    textPrimary: Color(0xFFF8FAFC),
    textMuted: Color(0xFFCBD5E1),
    onAccent: Color(0xFF052E1C),
  );

  static ZettiaPalette of(BuildContext context) {
    return Theme.of(context).brightness == Brightness.dark ? dark : light;
  }
}

String _formatBRL(int centavos) {
  final reais = (centavos / 100).toStringAsFixed(2).replaceAll('.', ',');
  return 'R\$ $reais';
}

String _formatData(String? iso) {
  if (iso == null || iso.length < 10) return '-';
  return '${iso.substring(8, 10)}/${iso.substring(5, 7)}/${iso.substring(0, 4)}';
}

/// Pílula discreta exibindo plano e canais simultâneos ativos.
class ZettiaPlanPill extends StatelessWidget {
  const ZettiaPlanPill({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: ZettiaLicenseService.instance,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final svc = ZettiaLicenseService.instance;
        final st = svc.state;
        final label = st.planoCodigo == 'ilimitado'
            ? '${st.planoNome} • ∞'
            : '${st.planoNome} • ${svc.conexoesAtivas}/${st.maxConexoes}';
        return InkWell(
          borderRadius: BorderRadius.circular(999),
          onTap: () => showDialog<void>(
            context: context,
            builder: (_) => const ZettiaLicenseDialog(),
          ),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
            decoration: BoxDecoration(
              color: st.licenciado ? p.accentSurface : p.surfaceCard,
              borderRadius: BorderRadius.circular(999),
              border: Border.all(
                color: st.licenciado ? p.accentBorder : p.surfaceBorder,
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  st.licenciado ? Icons.verified_outlined : Icons.person_outline,
                  size: 14,
                  color: st.licenciado ? p.accentText : p.textMuted,
                ),
                const SizedBox(width: 5),
                Text(
                  label,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: st.licenciado ? p.accentText : p.textPrimary,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

/// Botão discreto no rodapé para apoio comunitário via PIX (visível para todos os planos).
class ZettiaSupportFooterButton extends StatelessWidget {
  const ZettiaSupportFooterButton({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    if (kZettiaPlayStoreFlavor) {
      return const SizedBox.shrink();
    }
    final p = ZettiaPalette.of(context);
    return InkWell(
      borderRadius: BorderRadius.circular(8),
      onTap: () => showDialog<void>(
        context: context,
        builder: (_) => const ZettiaPixDialog(origem: 'app_rodape'),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.favorite, size: 14, color: p.accentText),
            const SizedBox(width: 5),
            Text(
              'Apoiar projeto',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: p.accentText,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Botão explícito no rodapé para ativação ou consulta de licença ZettiaDesk.
class ZettiaLicenseFooterButton extends StatelessWidget {
  const ZettiaLicenseFooterButton({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: ZettiaLicenseService.instance,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final licenciado = ZettiaLicenseService.instance.state.licenciado;
        return InkWell(
          borderRadius: BorderRadius.circular(8),
          onTap: () => showDialog<void>(
            context: context,
            builder: (_) => const ZettiaLicenseDialog(),
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  licenciado ? Icons.verified_user_outlined : Icons.vpn_key_outlined,
                  size: 14,
                  color: p.accentText,
                ),
                const SizedBox(width: 5),
                Text(
                  licenciado ? 'Minha Licença' : 'Ativar Licença',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: p.accentText,
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}

/// Botão discreto para alternar entre P2P Direto e Modo Firewall (HTTPS/WSS 443).
class ZettiaNetworkModeButton extends StatelessWidget {
  final bool compact;

  const ZettiaNetworkModeButton({Key? key, this.compact = false}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: ZettiaLicenseService.instance,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final svc = ZettiaLicenseService.instance;
        final wss = svc.modoFirewallWss;
        final cor = wss ? p.warning : p.textMuted;
        final content = Padding(
          padding: EdgeInsets.symmetric(horizontal: compact ? 8 : 8, vertical: compact ? 4 : 6),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                wss ? Icons.shield_outlined : Icons.bolt_outlined,
                size: compact ? 13 : 14,
                color: cor,
              ),
              const SizedBox(width: 4),
              Text(
                wss ? 'Firewall 443' : 'P2P Direto',
                style: TextStyle(
                  fontSize: compact ? 11.5 : 12,
                  fontWeight: wss ? FontWeight.w600 : FontWeight.w500,
                  color: cor,
                ),
              ),
            ],
          ),
        );
        return InkWell(
          borderRadius: BorderRadius.circular(compact ? 999 : 8),
          onTap: () async {
            final novo = !wss;
            await svc.definirModoFirewallWss(novo);
            if (!context.mounted) return;
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(
                  novo
                      ? 'Modo Firewall (HTTPS 443) ativado. Reconectando...'
                      : 'Modo P2P Direto ativado. Reconectando...',
                ),
                duration: const Duration(seconds: 3),
              ),
            );
          },
          child: compact
              ? Container(
                  decoration: BoxDecoration(
                    color: wss ? p.warningSurface : p.surfaceCard,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: wss ? p.warningBorder : p.surfaceBorder),
                  ),
                  child: content,
                )
              : content,
        );
      },
    );
  }
}

/// Banner discreto exibido quando há nova versão oficial disponível (nunca exibido no flavor Google Play).
class ZettiaUpdateBanner extends StatefulWidget {
  const ZettiaUpdateBanner({Key? key}) : super(key: key);

  @override
  State<ZettiaUpdateBanner> createState() => _ZettiaUpdateBannerState();
}

class _ZettiaUpdateBannerState extends State<ZettiaUpdateBanner> {
  bool _atualizando = false;
  double? _progresso;
  String _statusTexto = '';
  String? _erroAtualizacao;

  @override
  void initState() {
    super.initState();
    ZettiaLicenseService.instance.inicializar();
  }

  Future<void> _iniciarAtualizacao(ZettiaUpdateInfo upd) async {
    if (_atualizando) return;
    setState(() {
      _atualizando = true;
      _progresso = null;
      _statusTexto = 'Preparando atualização...';
      _erroAtualizacao = null;
    });
    final erro = await ZettiaUpdater.baixarEAtualizar(upd, (prog, status) {
      if (!mounted) return;
      setState(() {
        _progresso = prog;
        _statusTexto = status;
      });
    });
    if (!mounted) return;
    setState(() {
      _atualizando = false;
      _erroAtualizacao = erro;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (kZettiaPlayStoreFlavor) {
      return const SizedBox.shrink();
    }
    return AnimatedBuilder(
      animation: ZettiaLicenseService.instance,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final svc = ZettiaLicenseService.instance;
        final upd = svc.atualizacaoDisponivel;
        if (upd == null) return const SizedBox.shrink();
        return Container(
          width: double.infinity,
          margin: const EdgeInsets.only(top: 8, bottom: 4),
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
          decoration: BoxDecoration(
            color: p.accentSurface,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: p.accentBorder),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.system_update_alt, size: 18, color: p.accentText),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          'Nova versão do ZettiaDesk disponível (v${upd.version} • build #${upd.buildNumber})',
                          style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: p.textPrimary),
                        ),
                        if (!_atualizando && upd.notes.isNotEmpty)
                          Text(
                            upd.notes,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontSize: 11, color: p.textMuted),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 6),
                  if (!_atualizando)
                    ElevatedButton(
                      onPressed: () => _iniciarAtualizacao(upd),
                      style: ElevatedButton.styleFrom(
                        backgroundColor: p.accent,
                        foregroundColor: p.onAccent,
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        minimumSize: const Size(0, 30),
                      ),
                      child: const Text('Atualizar agora', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                    ),
                  if (!_atualizando)
                    IconButton(
                      tooltip: 'Fechar aviso',
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(minWidth: 26, minHeight: 26),
                      icon: Icon(Icons.close, size: 16, color: p.textMuted),
                      onPressed: svc.dispensarAtualizacao,
                    ),
                ],
              ),
              if (_atualizando) ...[
                const SizedBox(height: 6),
                LinearProgressIndicator(
                  value: _progresso,
                  minHeight: 5,
                  color: p.accent,
                  backgroundColor: p.surfaceBorder,
                ),
                const SizedBox(height: 4),
                Text(_statusTexto, style: TextStyle(fontSize: 11, color: p.textMuted)),
              ],
              if (_erroAtualizacao != null) ...[
                const SizedBox(height: 6),
                Text(
                  _erroAtualizacao!,
                  style: TextStyle(fontSize: 11, color: p.danger),
                ),
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: () => launchUrl(
                      Uri.parse(upd.downloadUrl),
                      mode: LaunchMode.externalApplication,
                    ),
                    child: Text('Abrir no navegador', style: TextStyle(fontSize: 11, color: p.accentText)),
                  ),
                ),
              ],
            ],
          ),
        );
      },
    );
  }
}

/// Painel maduro e prático de Conexões Recentes & Favoritos com pílula de plano e selo E2E.
class ZettiaRecentPeersPanel extends StatefulWidget {
  final Future<void> Function(String peerId) onConnectPeer;

  const ZettiaRecentPeersPanel({
    Key? key,
    required this.onConnectPeer,
  }) : super(key: key);

  @override
  State<ZettiaRecentPeersPanel> createState() => _ZettiaRecentPeersPanelState();
}

class _ZettiaRecentPeersPanelState extends State<ZettiaRecentPeersPanel> {
  @override
  void initState() {
    super.initState();
    ZettiaLicenseService.instance.inicializar();
  }

  Future<void> _editarApelido(ZettiaRecentPeer peer) async {
    final controller = TextEditingController(text: peer.apelido);
    final novo = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Apelido da estação'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLength: 50,
          decoration: const InputDecoration(
            hintText: 'Ex.: Caixa Loja 01 — Cliente Silva',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Cancelar'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(controller.text),
            child: const Text('Salvar'),
          ),
        ],
      ),
    );
    if (novo != null) {
      await ZettiaLicenseService.instance.atualizarApelidoRecente(peer.id, novo);
    }
  }

  @override
  Widget build(BuildContext context) {
    ZettiaLicenseService.instance.registrarContextoPrincipal(context);
    return AnimatedBuilder(
      animation: ZettiaLicenseService.instance,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final svc = ZettiaLicenseService.instance;
        final recentes = svc.state.recentes;
        final resumo = svc.resumoCliente;
        final alerta = resumo.alertaVencimento;
        return Padding(
          padding: const EdgeInsets.only(right: 12, bottom: 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Text(
                    'Conexões Recentes',
                    style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: p.textPrimary),
                  ),
                  const SizedBox(width: 8),
                  Icon(Icons.lock_outline, size: 13, color: p.accentText),
                  const SizedBox(width: 3),
                  Text(
                    'E2E',
                    style: TextStyle(fontSize: 11, color: p.accentText, fontWeight: FontWeight.w600),
                  ),
                  const Spacer(),
                  const ZettiaNetworkModeButton(compact: true),
                  const SizedBox(width: 6),
                  const ZettiaPlanPill(),
                ],
              ),
              const ZettiaUpdateBanner(),
              if (resumo.emCarencia || alerta != null) ...[
                const SizedBox(height: 8),
                InkWell(
                  borderRadius: BorderRadius.circular(10),
                  onTap: () => showDialog<void>(
                    context: context,
                    builder: (_) => const ZettiaLicenseDialog(),
                  ),
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                    decoration: BoxDecoration(
                      color: p.warningSurface,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: p.warningBorder),
                    ),
                    child: Row(
                      children: [
                        Icon(Icons.receipt_long_outlined, size: 16, color: p.warning),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            resumo.emCarencia
                                ? (kZettiaPlayStoreFlavor
                                    ? 'Licença corporativa em carência até ${_formatData(resumo.carenciaAte)}. Consulte o administrador da sua empresa.'
                                    : 'Plano em carência até ${_formatData(resumo.carenciaAte)}. Clique para pagar via PIX.')
                                : (kZettiaPlayStoreFlavor
                                    ? 'Fatura ${alerta!.numero} vence em ${_formatData(alerta.vencimentoEm)}. Consulte sua equipe financeira.'
                                    : 'Fatura ${alerta!.numero} (${_formatBRL(alerta.valorCentavos)}) vence em ${_formatData(alerta.vencimentoEm)}.'),
                            style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: p.textPrimary),
                          ),
                        ),
                        if (!kZettiaPlayStoreFlavor)
                          Text('Ver / PIX', style: TextStyle(fontSize: 11, color: p.warning, fontWeight: FontWeight.w700)),
                      ],
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 10),
              Expanded(
                child: recentes.isEmpty
                    ? Center(
                        child: Container(
                          constraints: const BoxConstraints(maxWidth: 420),
                          padding: const EdgeInsets.all(22),
                          decoration: BoxDecoration(
                            color: p.accentSurface,
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: p.accentBorder),
                          ),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.shield_outlined, size: 38, color: p.accentText),
                              const SizedBox(height: 10),
                              Text(
                                'ZettiaDesk • Conexão Direta P2P',
                                style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: p.textPrimary),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                'Digite o ID do computador parceiro acima. Os últimos clientes atendidos aparecerão aqui para reconexão em 1 clique.',
                                textAlign: TextAlign.center,
                                style: TextStyle(fontSize: 12.5, color: p.textMuted),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.separated(
                        itemCount: recentes.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 6),
                        itemBuilder: (ctx, i) {
                          final peer = recentes[i];
                          return Material(
                            color: p.surfaceCard,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(10),
                              side: BorderSide(color: p.surfaceBorder.withOpacity(p.isDark ? 0.6 : 0.9)),
                            ),
                            child: InkWell(
                              borderRadius: BorderRadius.circular(10),
                              onTap: () => widget.onConnectPeer(peer.id),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                child: Row(
                                  children: [
                                    Icon(
                                      peer.favorito ? Icons.star : Icons.desktop_windows_outlined,
                                      size: 18,
                                      color: peer.favorito ? p.warning : p.accentText,
                                    ),
                                    const SizedBox(width: 10),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            peer.apelido.isNotEmpty ? peer.apelido : peer.id,
                                            style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: p.textPrimary),
                                            overflow: TextOverflow.ellipsis,
                                          ),
                                          if (peer.apelido.isNotEmpty)
                                            Text(
                                              peer.id,
                                              style: TextStyle(fontSize: 11, color: p.textMuted),
                                            ),
                                        ],
                                      ),
                                    ),
                                    IconButton(
                                      tooltip: 'Favoritar',
                                      iconSize: 17,
                                      onPressed: () => ZettiaLicenseService.instance.alternarFavoritoRecente(peer.id),
                                      icon: Icon(
                                        peer.favorito ? Icons.star : Icons.star_border,
                                        color: peer.favorito ? p.warning : p.textMuted,
                                      ),
                                    ),
                                    IconButton(
                                      tooltip: 'Editar apelido',
                                      iconSize: 16,
                                      onPressed: () => _editarApelido(peer),
                                      icon: Icon(Icons.edit_outlined, color: p.textMuted),
                                    ),
                                    IconButton(
                                      tooltip: 'Remover dos recentes',
                                      iconSize: 16,
                                      onPressed: () => ZettiaLicenseService.instance.removerRecente(peer.id),
                                      icon: Icon(Icons.close, color: p.textMuted),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        );
      },
    );
  }
}

/// Painel reutilizável de ativação e consulta de licença por CPF/CNPJ + Código (12m / 7d CDC / LGPD).
class ZettiaLicensePanel extends StatefulWidget {
  final bool inDialog;
  final VoidCallback? onClose;

  const ZettiaLicensePanel({
    Key? key,
    this.inDialog = true,
    this.onClose,
  }) : super(key: key);

  @override
  State<ZettiaLicensePanel> createState() => _ZettiaLicensePanelState();
}

class _ZettiaLicensePanelState extends State<ZettiaLicensePanel> {
  final _cnpjCtrl = TextEditingController();
  final _codigoCtrl = TextEditingController();
  bool _aceiteLgpd = true;
  bool _carregando = false;
  String? _erro;
  String? _sucesso;

  @override
  void initState() {
    super.initState();
    if (ZettiaLicenseService.instance.state.licenciado) {
      ZettiaLicenseService.instance.obterResumoCliente();
    }
  }

  Future<void> _abrirPixFatura(ZettiaFatura fatura) async {
    try {
      final pix = await ZettiaLicenseService.instance.gerarPixFatura(fatura.id);
      if (!mounted) return;
      if (pix == null || pix.payloadCopiaCola.isEmpty) {
        setState(() => _erro = 'Não foi possível gerar o PIX desta fatura agora.');
        return;
      }
      await showDialog<void>(
        context: context,
        builder: (ctx) {
          final p = ZettiaPalette.of(ctx);
          return AlertDialog(
            title: Text('Pagar Fatura ${fatura.numero}'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  '${_formatBRL(pix.valorCentavos)} • Vencimento ${_formatData(fatura.vencimentoEm)}',
                  style: TextStyle(fontWeight: FontWeight.w600, color: p.textPrimary),
                ),
                const SizedBox(height: 12),
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: p.surfaceBorder),
                  ),
                  child: QrImageView(data: pix.payloadCopiaCola, size: 190, backgroundColor: Colors.white),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: () {
                    Clipboard.setData(ClipboardData(text: pix.payloadCopiaCola));
                    ScaffoldMessenger.of(ctx).showSnackBar(
                      const SnackBar(content: Text('Código PIX Copia e Cola copiado!')),
                    );
                  },
                  icon: const Icon(Icons.copy, size: 16),
                  label: const Text('Copiar PIX Copia e Cola'),
                ),
              ],
            ),
            actions: [
              TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Fechar')),
            ],
          );
        },
      );
    } catch (_) {
      if (!mounted) return;
      setState(() => _erro = 'Falha ao consultar o QR Code PIX da fatura.');
    }
  }

  @override
  void dispose() {
    _cnpjCtrl.dispose();
    _codigoCtrl.dispose();
    super.dispose();
  }

  Future<void> _ativar() async {
    if (!_aceiteLgpd) {
      setState(() => _erro = 'Confirme a ciência dos Termos de Uso e Política LGPD.');
      return;
    }
    setState(() {
      _carregando = true;
      _erro = null;
      _sucesso = null;
    });
    final erro = await ZettiaLicenseService.instance.ativarPorCnpj(
      cnpj: _cnpjCtrl.text,
      codigo: _codigoCtrl.text,
    );
    if (!mounted) return;
    setState(() {
      _carregando = false;
      _erro = erro;
      if (erro == null) {
        _sucesso = 'Licença ativada com sucesso!';
        _codigoCtrl.clear();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final svc = ZettiaLicenseService.instance;
    return AnimatedBuilder(
      animation: svc,
      builder: (context, _) {
        final p = ZettiaPalette.of(context);
        final st = svc.state;
        final ilimitado = st.planoCodigo == 'ilimitado';
        final conexoesTexto = ilimitado
            ? 'conexões simultâneas ilimitadas'
            : '${st.maxConexoes} conexão(ões) simultânea(s)';
        final faturas = svc.resumoCliente.faturas;
        return Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: p.accentSurface,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: p.accentBorder),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Plano atual: ${st.planoNome} ($conexoesTexto)',
                    style: TextStyle(fontWeight: FontWeight.w600, color: p.textPrimary),
                  ),
                  if (st.licenciado) ...[
                    const SizedBox(height: 4),
                    Text('CPF/CNPJ: ${st.cnpjMascarado} • ${st.razaoSocial}', style: TextStyle(fontSize: 12, color: p.textMuted)),
                    Text('Vigência até: ${_formatData(st.validaAte)}', style: TextStyle(fontSize: 12, color: p.textMuted)),
                    if (!ilimitado) ...[
                      Text('Fidelidade 12 meses até: ${_formatData(st.fidelidadeAte)}', style: TextStyle(fontSize: 12, color: p.textMuted)),
                      Text('Garantia grátis 7 dias (CDC) até: ${_formatData(st.arrependimentoAte)}', style: TextStyle(fontSize: 12, color: p.textMuted)),
                    ],
                  ] else ...[
                    const SizedBox(height: 4),
                    Text(
                      kZettiaPlayStoreFlavor
                          ? 'Ative o código corporativo fornecido pelo administrador da sua empresa.'
                          : 'Ative seu código corporativo para liberar 3, 5 ou 8+ conexões simultâneas e remover o convite automático pós-sessão.',
                      style: TextStyle(fontSize: 12, color: p.textMuted),
                    ),
                  ],
                ],
              ),
            ),
            const SizedBox(height: 14),
            TextField(
              controller: _cnpjCtrl,
              decoration: const InputDecoration(
                labelText: 'CPF ou CNPJ',
                hintText: '000.000.000-00 ou 00.000.000/0000-00',
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: _codigoCtrl,
              decoration: const InputDecoration(
                labelText: 'Código de ativação',
                hintText: 'XXXX-XXXX-XXXX-XXXX',
              ),
            ),
            const SizedBox(height: 10),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              value: _aceiteLgpd,
              onChanged: (v) => setState(() => _aceiteLgpd = v == true),
              title: Text(
                'Estou ciente dos Termos (12 meses / 7 dias CDC), LGPD e que gravações ou atos praticados no acesso remoto são de minha exclusiva responsabilidade.',
                style: TextStyle(fontSize: 11.5, color: p.textMuted),
              ),
            ),
            if (_erro != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(_erro!, style: TextStyle(color: p.danger, fontSize: 12, fontWeight: FontWeight.w500)),
              ),
            if (_sucesso != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(_sucesso!, style: TextStyle(color: p.accentText, fontSize: 12, fontWeight: FontWeight.w600)),
              ),
            if (st.licenciado && faturas.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Minhas Faturas', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: p.textPrimary)),
                    const SizedBox(height: 6),
                    ...faturas.take(4).map((f) {
                      final podePagar = f.status == 'aberta' || f.status == 'vencida';
                      return Container(
                        margin: const EdgeInsets.only(bottom: 6),
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                        decoration: BoxDecoration(
                          color: p.surfaceCard,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: p.surfaceBorder.withOpacity(p.isDark ? 0.5 : 0.85)),
                        ),
                        child: Row(
                          children: [
                            Expanded(
                              child: Text(
                                '${f.numero} • ${_formatBRL(f.valorCentavos)} • ${_formatData(f.vencimentoEm)} (${f.status})',
                                style: TextStyle(fontSize: 11.5, color: p.textPrimary),
                              ),
                            ),
                            if (podePagar && !kZettiaPlayStoreFlavor)
                              TextButton(
                                onPressed: () => _abrirPixFatura(f),
                                child: Text('Pagar PIX', style: TextStyle(fontSize: 11.5, color: p.accentText)),
                              ),
                          ],
                        ),
                      );
                    }),
                  ],
                ),
              ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              alignment: WrapAlignment.end,
              children: [
                if (!kZettiaPlayStoreFlavor)
                  TextButton(
                    onPressed: () => launchUrl(Uri.parse(kZettiaPortalUrl)),
                    child: const Text('Ver Planos'),
                  ),
                TextButton(
                  onPressed: () => launchUrl(Uri.parse(kZettiaTermsUrl)),
                  child: const Text('Termos & LGPD'),
                ),
                if (st.licenciado)
                  TextButton(
                    onPressed: () async {
                      await svc.desconectarLicenca();
                      if (widget.inDialog && widget.onClose != null && mounted) {
                        widget.onClose!();
                      }
                    },
                    child: const Text('Desconectar'),
                  ),
                ElevatedButton(
                  onPressed: _carregando ? null : _ativar,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: p.accent,
                    foregroundColor: p.onAccent,
                  ),
                  child: Text(_carregando ? 'Ativando...' : 'Ativar Licença'),
                ),
                if (widget.inDialog && widget.onClose != null)
                  TextButton(
                    onPressed: widget.onClose,
                    child: const Text('Fechar'),
                  ),
              ],
            ),
          ],
        );
      },
    );
  }
}

/// Diálogo de ativação e consulta de licença por CPF/CNPJ + Código (12m / 7d CDC / LGPD).
class ZettiaLicenseDialog extends StatelessWidget {
  const ZettiaLicenseDialog({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final p = ZettiaPalette.of(context);
    return AlertDialog(
      title: Row(
        children: [
          Icon(Icons.verified_user_outlined, color: p.accentText),
          const SizedBox(width: 8),
          const Text('Licença & Plano ZettiaDesk'),
        ],
      ),
      content: SizedBox(
        width: 440,
        child: SingleChildScrollView(
          child: ZettiaLicensePanel(
            inDialog: true,
            onClose: () => Navigator.of(context).pop(),
          ),
        ),
      ),
    );
  }
}

/// Aba "Licença" dentro de Configurações do Desktop (substitui a aba legada Conta do RustDesk Pro).
class ZettiaAccountSettingsPage extends StatelessWidget {
  const ZettiaAccountSettingsPage({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    final p = ZettiaPalette.of(context);
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 540),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.verified_user_outlined, color: p.accentText, size: 22),
                const SizedBox(width: 8),
                Text(
                  'Licença & Plano ZettiaDesk',
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.w600, color: p.textPrimary),
                ),
              ],
            ),
            const SizedBox(height: 16),
            const ZettiaLicensePanel(inDialog: false),
          ],
        ),
      ),
    );
  }
}

/// Modal exibido quando o limite de conexões simultâneas do plano atual é atingido.
class ZettiaUpgradeDialog extends StatelessWidget {
  final String planoAtual;
  final int maxConexoes;

  const ZettiaUpgradeDialog({
    Key? key,
    required this.planoAtual,
    required this.maxConexoes,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Limite de conexões simultâneas'),
      content: SizedBox(
        width: 420,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              planoAtual == 'Gratuito'
                  ? 'O plano Gratuito é liberado permanentemente para 1 conexão ativa por vez. Feche a conexão atual para iniciar outra ou amplie para múltiplos canais simultâneos:'
                  : 'Seu plano $planoAtual permite até $maxConexoes conexão(ões) ativa(s) simultaneamente.',
              style: const TextStyle(fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 12),
            const Text('Amplie seus canais simultâneos com planos em Reais:'),
            const SizedBox(height: 8),
            const Text('• Plus: até 3 canais — R\$ 49/mês'),
            const Text('• Profissional: até 5 canais — R\$ 79/mês'),
            const Text('• Enterprise: 8+ canais — a partir de R\$ 119/mês'),
            const SizedBox(height: 10),
            const Text(
              'Contrato mínimo de 12 meses • 7 dias grátis para cancelamento (CDC Art. 49).',
              style: TextStyle(fontSize: 11.5),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () {
            Navigator.of(context).pop();
            showDialog<void>(context: context, builder: (_) => const ZettiaLicenseDialog());
          },
          child: const Text('Ativar código'),
        ),
        ElevatedButton(
          onPressed: () => launchUrl(Uri.parse(kZettiaPortalUrl)),
          child: const Text('Ver Planos'),
        ),
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text('Fechar'),
        ),
      ],
    );
  }
}

/// Modal de apoio comunitário PIX com valor editável (R$ 8,00 sugerido), QR Code e meta VPS R$ 3.000,00.
class ZettiaPixDialog extends StatefulWidget {
  final String origem;
  final int valorInicialCentavos;

  const ZettiaPixDialog({
    Key? key,
    required this.origem,
    this.valorInicialCentavos = 800,
  }) : super(key: key);

  @override
  State<ZettiaPixDialog> createState() => _ZettiaPixDialogState();
}

class _ZettiaPixDialogState extends State<ZettiaPixDialog> {
  late final TextEditingController _valorCtrl;
  ZettiaPixPayload? _pix;
  bool _carregando = false;
  String? _statusMsg;

  @override
  void initState() {
    super.initState();
    final inicial = (widget.valorInicialCentavos / 100).round();
    _valorCtrl = TextEditingController(text: '$inicial');
    _gerar();
  }

  @override
  void dispose() {
    _valorCtrl.dispose();
    super.dispose();
  }

  Future<void> _gerar([int? overrideReais]) async {
    if (overrideReais != null) {
      _valorCtrl.text = '$overrideReais';
    }
    final parsed = double.tryParse(_valorCtrl.text.replaceAll(',', '.').trim());
    if (parsed == null || parsed < 1) {
      setState(() => _statusMsg = 'Informe um valor a partir de R\$ 1,00.');
      return;
    }
    setState(() {
      _carregando = true;
      _statusMsg = null;
    });
    try {
      final pix = await ZettiaLicenseService.instance.gerarPix(
        valorCentavos: (parsed * 100).round(),
        origem: widget.origem,
      );
      if (!mounted) return;
      setState(() {
        _pix = pix;
        _carregando = false;
        _statusMsg = pix == null
            ? 'Apoie também pelo portal desk.zettia.com.br/#apoiar.'
            : 'QR Code pronto para ${_formatBRL(pix.valorCentavos)}.';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _carregando = false;
        _statusMsg = 'Servidor PIX indisponível no momento. Tente novamente em instantes.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = ZettiaPalette.of(context);
    final meta = _pix?.metaVps ?? ZettiaLicenseService.instance.metaVps;
    final pct = (meta.percentual / 100.0).clamp(0.0, 1.0);
    return AlertDialog(
      title: Row(
        children: [
          Icon(Icons.favorite, color: p.accentText),
          const SizedBox(width: 8),
          const Text('Apoie o ZettiaDesk'),
        ],
      ),
      content: SizedBox(
        width: 400,
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                'Seu apoio voluntário mantém o ZettiaDesk gratuito e nos ajuda a alcançar a meta de R\$ 3.000,00 para um VPS dedicado na nuvem.',
                style: TextStyle(fontSize: 12.5, color: p.textMuted),
              ),
              const SizedBox(height: 10),
              LinearProgressIndicator(
                value: pct,
                minHeight: 8,
                backgroundColor: p.surfaceBorder,
                color: p.accent,
              ),
              const SizedBox(height: 4),
              Text(
                'Meta VPS: ${_formatBRL(meta.arrecadadoCentavos)} / ${_formatBRL(meta.metaCentavos)} (${meta.percentual.toStringAsFixed(1)}%)',
                style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: p.textPrimary),
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 6,
                children: [8, 16, 40, 80].map((v) {
                  return ActionChip(
                    label: Text('R\$ $v'),
                    onPressed: _carregando ? null : () => _gerar(v),
                  );
                }).toList(),
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _valorCtrl,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        prefixText: 'R\$ ',
                        labelText: 'Valor livre',
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton(
                    onPressed: _carregando ? null : () => _gerar(),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: p.accent,
                      foregroundColor: p.onAccent,
                    ),
                    child: const Text('Atualizar'),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              if (_carregando)
                const Padding(
                  padding: EdgeInsets.all(24),
                  child: CircularProgressIndicator(),
                )
              else if (_pix != null && _pix!.payloadCopiaCola.isNotEmpty) ...[
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: p.surfaceBorder),
                  ),
                  child: QrImageView(
                    data: _pix!.payloadCopiaCola,
                    size: 180,
                    backgroundColor: Colors.white,
                  ),
                ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: () {
                    Clipboard.setData(ClipboardData(text: _pix!.payloadCopiaCola));
                    setState(() => _statusMsg = 'Código PIX Copia e Cola copiado!');
                  },
                  icon: const Icon(Icons.copy, size: 16),
                  label: const Text('Copiar PIX Copia e Cola'),
                ),
              ],
              if (_statusMsg != null)
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    _statusMsg!,
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 11.5, color: p.accentText, fontWeight: FontWeight.w500),
                  ),
                ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => launchUrl(Uri.parse(kZettiaPrivacyUrl)),
          child: const Text('Privacidade'),
        ),
        ElevatedButton(
          onPressed: () => Navigator.of(context).pop(),
          style: ElevatedButton.styleFrom(
            backgroundColor: p.accent,
            foregroundColor: p.onAccent,
          ),
          child: const Text('Agora não / Fechar'),
        ),
      ],
    );
  }
}

/// Divulgação Proeminente exigida pela política da Google Play para AccessibilityService.
Future<bool> showZettiaAccessibilityDisclosure(BuildContext context) async {
  final accepted = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) {
      final p = ZettiaPalette.of(ctx);
      return AlertDialog(
        title: Row(
          children: [
            Icon(Icons.accessibility_new, color: p.accentText),
            const SizedBox(width: 8),
            const Expanded(child: Text('Permissão de Controle Remoto')),
          ],
        ),
        content: const SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'O ZettiaDesk utiliza a API de Acessibilidade do Android (AccessibilityService) exclusivamente para permitir que o técnico autorizado execute toques, gestos e digitação na sua tela durante uma sessão de suporte remoto iniciada por você.',
                style: TextStyle(fontSize: 13),
              ),
              SizedBox(height: 10),
              Text(
                '• Nenhuma informação da sua tela é coletada ou armazenada em servidores da Zettia.\n'
                '• O controle só funciona enquanto você mantiver o compartilhamento ativo.\n'
                '• Você pode revogar essa permissão a qualquer momento em Configurações → Acessibilidade.',
                style: TextStyle(fontSize: 12),
              ),
              SizedBox(height: 10),
              Text(
                'Como ativar:\n'
                '1. Em Acessibilidade → Apps instalados, ative "ZettiaDesk Controle Remoto".\n'
                '2. No Android 13+, se o botão estiver bloqueado, abra Informações do App ZettiaDesk → menu ⋮ → "Permitir configurações restritas".',
                style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancelar'),
          ),
          ElevatedButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            style: ElevatedButton.styleFrom(
              backgroundColor: p.accent,
              foregroundColor: p.onAccent,
            ),
            child: const Text('Entendi, continuar'),
          ),
        ],
      );
    },
  );
  return accepted == true;
}
