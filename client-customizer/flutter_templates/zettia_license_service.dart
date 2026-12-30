// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:http/http.dart' as http;

import 'zettia_build_config.dart';
import 'zettia_storage.dart';
import 'zettia_widgets.dart';

class ZettiaMetaVps {
  final int arrecadadoCentavos;
  final int metaCentavos;
  final double percentual;
  final int totalApoiadores;

  const ZettiaMetaVps({
    this.arrecadadoCentavos = 0,
    this.metaCentavos = 300000,
    this.percentual = 0.0,
    this.totalApoiadores = 0,
  });

  factory ZettiaMetaVps.fromJson(Map<String, dynamic>? json) {
    if (json == null) return const ZettiaMetaVps();
    return ZettiaMetaVps(
      arrecadadoCentavos: int.tryParse((json['arrecadado_centavos'] ?? '0').toString()) ?? 0,
      metaCentavos: int.tryParse((json['meta_centavos'] ?? '300000').toString()) ?? 300000,
      percentual: double.tryParse((json['percentual'] ?? '0').toString()) ?? 0.0,
      totalApoiadores: int.tryParse((json['total_apoiadores'] ?? '0').toString()) ?? 0,
    );
  }
}

class ZettiaPixPayload {
  final String txid;
  final int valorCentavos;
  final String payloadCopiaCola;
  final String chavePixMascarada;
  final ZettiaMetaVps metaVps;

  const ZettiaPixPayload({
    required this.txid,
    required this.valorCentavos,
    required this.payloadCopiaCola,
    required this.chavePixMascarada,
    required this.metaVps,
  });
}

class ZettiaFatura {
  final int id;
  final String numero;
  final String competenciaYm;
  final String descricao;
  final int valorCentavos;
  final String vencimentoEm;
  final String status;

  const ZettiaFatura({
    required this.id,
    required this.numero,
    this.competenciaYm = '',
    this.descricao = '',
    required this.valorCentavos,
    required this.vencimentoEm,
    required this.status,
  });

  factory ZettiaFatura.fromJson(Map<String, dynamic> json) {
    return ZettiaFatura(
      id: int.tryParse((json['id'] ?? '0').toString()) ?? 0,
      numero: (json['numero'] ?? '').toString(),
      competenciaYm: (json['competencia_ym'] ?? '').toString(),
      descricao: (json['descricao'] ?? '').toString(),
      valorCentavos: int.tryParse((json['valor_centavos'] ?? '0').toString()) ?? 0,
      vencimentoEm: (json['vencimento_em'] ?? '').toString(),
      status: (json['status'] ?? 'aberta').toString(),
    );
  }
}

class ZettiaClienteResumo {
  final bool emCarencia;
  final String? carenciaAte;
  final ZettiaFatura? alertaVencimento;
  final List<ZettiaFatura> faturas;

  const ZettiaClienteResumo({
    this.emCarencia = false,
    this.carenciaAte,
    this.alertaVencimento,
    this.faturas = const [],
  });
}

class ZettiaInfraConfig {
  final String p2pHost;
  final String wsHost;
  final bool fallbackWssAtivo;
  final String observacao;

  const ZettiaInfraConfig({
    this.p2pHost = 'p2p.zettia.com.br',
    this.wsHost = 'ws.zettia.com.br',
    this.fallbackWssAtivo = true,
    this.observacao = '',
  });
}

class ZettiaUpdateInfo {
  final String version;
  final int buildNumber;
  final String downloadUrl;
  final String portalUrl;
  final String notes;

  const ZettiaUpdateInfo({
    required this.version,
    required this.buildNumber,
    required this.downloadUrl,
    required this.portalUrl,
    this.notes = '',
  });
}

class ZettiaActiveSession {
  final String sessaoUuid;
  final String peerId;
  final DateTime iniciadaEm;

  ZettiaActiveSession({
    required this.sessaoUuid,
    required this.peerId,
    required this.iniciadaEm,
  });
}

class ZettiaLicenseService extends ChangeNotifier {
  ZettiaLicenseService._();

  static final ZettiaLicenseService instance = ZettiaLicenseService._();
  static const Duration _timeout = Duration(seconds: 4);

  final ZettiaStorage _storage = ZettiaStorage();
  final Map<String, ZettiaActiveSession> _sessoesPorPeer = {};

  ZettiaLocalState _state = const ZettiaLocalState(dispositivoHash: '');
  ZettiaMetaVps _metaVps = const ZettiaMetaVps();
  ZettiaClienteResumo _resumoCliente = const ZettiaClienteResumo();
  ZettiaUpdateInfo? _atualizacaoDisponivel;
  bool _atualizacaoDispensada = false;
  ZettiaInfraConfig _infra = const ZettiaInfraConfig();
  bool _modoFirewallWss = false;
  bool _fallbackAutoTentado = false;
  int _tentativasP2pFalhas = 0;
  static const int _maxTentativasP2p = 3;
  Timer? _fallbackTimer;
  int _conexoesAtivas = 0;
  bool _inicializado = false;
  Timer? _heartbeatTimer;
  Timer? _closedWatcherTimer;
  BuildContext? _mainContext;

  ZettiaLocalState get state => _state;
  ZettiaMetaVps get metaVps => _metaVps;
  ZettiaClienteResumo get resumoCliente => _resumoCliente;
  ZettiaUpdateInfo? get atualizacaoDisponivel => _atualizacaoDispensada ? null : _atualizacaoDisponivel;
  ZettiaInfraConfig get infra => _infra;
  bool get modoFirewallWss => _modoFirewallWss;
  int get conexoesAtivas => _conexoesAtivas;
  bool get apiConfigurada => kZettiaLicenseApiUrl.trim().isNotEmpty;

  String get _apiBase => kZettiaLicenseApiUrl.trim().replaceAll(RegExp(r'/+$'), '');

  String get _plataforma {
    if (Platform.isWindows) return 'windows';
    if (Platform.isLinux) return 'linux';
    if (Platform.isMacOS) return 'macos';
    if (Platform.isAndroid) return 'android';
    return 'desktop';
  }

  Future<void> inicializar() async {
    if (_inicializado) return;
    _inicializado = true;
    _state = await _storage.carregar();
    await _restaurarP2pNaInicializacao();
    notifyListeners();
    if (apiConfigurada) {
      unawaited(atualizarStatus());
      unawaited(obterMetaVps());
      unawaited(obterInfraestrutura());
    }
    unawaited(verificarAtualizacao());
    _tentativasP2pFalhas = 0;
    _fallbackTimer?.cancel();
    _fallbackTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      unawaited(_verificarFallbackFirewall());
    });
    _heartbeatTimer?.cancel();
    _heartbeatTimer = Timer.periodic(const Duration(seconds: 30), (_) {
      _enviarHeartbeats();
    });
    _closedWatcherTimer?.cancel();
    _closedWatcherTimer = Timer.periodic(const Duration(seconds: 1), (_) {
      _processarEventosDeFechamento();
    });
  }

  /// Sempre inicia tentando P2P direto; se a rede atual bloquear 21116, cai silenciosamente para HTTPS/WSS 443.
  Future<void> _restaurarP2pNaInicializacao() async {
    try {
      final wsOpt = (await bind.mainGetOption(key: 'allow-websocket')).trim().toUpperCase();
      if (wsOpt == 'Y') {
        await bind.mainSetOption(key: 'allow-websocket', value: 'N');
        await bind.mainSetOption(key: 'custom-rendezvous-server', value: _infra.p2pHost);
        await bind.mainSetOption(key: 'relay-server', value: '');
      }
      _modoFirewallWss = false;
    } catch (_) {}
  }

  void dispensarAtualizacao() {
    if (!_atualizacaoDispensada) {
      _atualizacaoDispensada = true;
      notifyListeners();
    }
  }

  static bool _hostZettiaValido(String host) {
    final limpo = host.trim().toLowerCase();
    return RegExp(r'^[a-z0-9-]+(\.[a-z0-9-]+)*\.zettia\.com\.br$').hasMatch(limpo);
  }

  Future<void> obterInfraestrutura() async {
    if (!apiConfigurada) return;
    try {
      final res = await http
          .get(Uri.parse('$_apiBase/public/infra'))
          .timeout(const Duration(seconds: 3));
      if (res.statusCode != 200) return;
      final body = _decodeMap(res.body);
      if (body == null) return;
      final p2pRaw = (body['p2p_host'] ?? '').toString().trim().toLowerCase();
      final wsRaw = (body['ws_host'] ?? '').toString().trim().toLowerCase();
      final p2pHost = _hostZettiaValido(p2pRaw) ? p2pRaw : _infra.p2pHost;
      final wsHost = _hostZettiaValido(wsRaw) ? wsRaw : '';
      final fallback = body['fallback_wss_ativo'] == true;
      final observacao = (body['observacao'] ?? '').toString().trim();

      _infra = ZettiaInfraConfig(
        p2pHost: p2pHost,
        wsHost: wsHost,
        fallbackWssAtivo: fallback,
        observacao: observacao,
      );
      if (!_modoFirewallWss && _hostZettiaValido(p2pHost)) {
        try {
          final atual = (await bind.mainGetOption(key: 'custom-rendezvous-server')).trim().toLowerCase();
          if (atual != p2pHost) {
            await bind.mainSetOption(key: 'custom-rendezvous-server', value: p2pHost);
            await bind.mainSetOption(key: 'relay-server', value: '');
          }
        } catch (_) {}
      }
      notifyListeners();
    } catch (_) {}
  }

  Future<void> definirModoFirewallWss(bool ativo) async {
    final hostWs = _hostZettiaValido(_infra.wsHost) ? _infra.wsHost : 'ws.zettia.com.br';
    final hostP2p = _hostZettiaValido(_infra.p2pHost) ? _infra.p2pHost : 'p2p.zettia.com.br';
    try {
      if (ativo) {
        await bind.mainSetOption(key: 'custom-rendezvous-server', value: hostWs);
        await bind.mainSetOption(key: 'relay-server', value: hostWs);
        await bind.mainSetOption(key: 'allow-websocket', value: 'Y');
        _modoFirewallWss = true;
      } else {
        await bind.mainSetOption(key: 'allow-websocket', value: 'N');
        await bind.mainSetOption(key: 'custom-rendezvous-server', value: hostP2p);
        await bind.mainSetOption(key: 'relay-server', value: '');
        _modoFirewallWss = false;
      }
      notifyListeners();
    } catch (_) {}
  }

  Future<void> _verificarFallbackFirewall() async {
    if (_modoFirewallWss || _fallbackAutoTentado) {
      _fallbackTimer?.cancel();
      return;
    }
    if (!_infra.fallbackWssAtivo || !_hostZettiaValido(_infra.wsHost)) {
      return;
    }
    try {
      final stopService = (await bind.mainGetOption(key: 'stop-service')).trim().toUpperCase();
      if (stopService == 'Y') return;
      final raw = await bind.mainGetConnectStatus();
      final status = _decodeMap(raw);
      final statusNum = int.tryParse((status?['status_num'] ?? '0').toString()) ?? 0;
      if (statusNum == 1) {
        _tentativasP2pFalhas = 0;
        _fallbackTimer?.cancel();
        return;
      }
      _tentativasP2pFalhas += 1;
      if (_tentativasP2pFalhas < _maxTentativasP2p) {
        return;
      }
      _fallbackAutoTentado = true;
      _fallbackTimer?.cancel();
      await definirModoFirewallWss(true);
    } catch (_) {}
  }

  Future<void> verificarAtualizacao() async {
    if (kZettiaPlayStoreFlavor || kZettiaBuildNumber <= 0 || kZettiaVersionCheckUrl.trim().isEmpty) {
      return;
    }
    try {
      final res = await http
          .get(Uri.parse(kZettiaVersionCheckUrl))
          .timeout(const Duration(seconds: 3));
      if (res.statusCode != 200) return;
      final body = _decodeMap(res.body);
      if (body == null) return;
      final remoteBuild = int.tryParse((body['build_number'] ?? '0').toString()) ?? 0;
      if (remoteBuild <= kZettiaBuildNumber) return;

      final portalRaw = (body['portal_url'] ?? 'https://desk.zettia.com.br/').toString();
      final portalUrl = portalRaw.startsWith('https://desk.zettia.com.br/')
          ? portalRaw
          : 'https://desk.zettia.com.br/';
      final downloads = body['downloads'];
      String downloadUrl = portalUrl;
      if (downloads is Map && downloads[_plataforma] is String) {
        final candidato = (downloads[_plataforma] as String).trim();
        if (candidato.startsWith('https://desk.zettia.com.br/')) {
          downloadUrl = candidato;
        }
      }

      _atualizacaoDisponivel = ZettiaUpdateInfo(
        version: (body['version'] ?? kZettiaAppVersion).toString(),
        buildNumber: remoteBuild,
        downloadUrl: downloadUrl,
        portalUrl: portalUrl,
        notes: (body['notes'] ?? '').toString().trim(),
      );
      _atualizacaoDispensada = false;
      notifyListeners();
    } catch (_) {}
  }

  void registrarContextoPrincipal(BuildContext context) {
    _mainContext = context;
  }

  Map<String, String> _headers() {
    final map = <String, String>{'Content-Type': 'application/json'};
    if (_state.tokenLicenca.isNotEmpty) {
      map['Authorization'] = 'Bearer ${_state.tokenLicenca}';
    }
    return map;
  }

  Future<void> registrarRecente(String peerId) async {
    final limpo = peerId.replaceAll(' ', '').trim();
    if (limpo.isEmpty) return;
    await inicializar();
    final atual = List<ZettiaRecentPeer>.from(_state.recentes);
    final idx = atual.indexWhere((e) => e.id == limpo);
    final agoraIso = DateTime.now().toUtc().toIso8601String();
    if (idx >= 0) {
      atual[idx] = atual[idx].copyWith(ultimoAcessoEm: agoraIso);
    } else {
      atual.insert(0, ZettiaRecentPeer(id: limpo, ultimoAcessoEm: agoraIso));
    }
    atual.sort((a, b) {
      if (a.favorito != b.favorito) return a.favorito ? -1 : 1;
      return b.ultimoAcessoEm.compareTo(a.ultimoAcessoEm);
    });
    if (atual.length > 30) atual.removeRange(30, atual.length);
    _state = _state.copyWith(recentes: atual);
    await _storage.salvar(_state);
    notifyListeners();
  }

  Future<void> atualizarApelidoRecente(String peerId, String apelido) async {
    final atual = List<ZettiaRecentPeer>.from(_state.recentes);
    final idx = atual.indexWhere((e) => e.id == peerId);
    if (idx < 0) return;
    atual[idx] = atual[idx].copyWith(apelido: apelido.trim());
    _state = _state.copyWith(recentes: atual);
    await _storage.salvar(_state);
    notifyListeners();
  }

  Future<void> alternarFavoritoRecente(String peerId) async {
    final atual = List<ZettiaRecentPeer>.from(_state.recentes);
    final idx = atual.indexWhere((e) => e.id == peerId);
    if (idx < 0) return;
    atual[idx] = atual[idx].copyWith(favorito: !atual[idx].favorito);
    atual.sort((a, b) {
      if (a.favorito != b.favorito) return a.favorito ? -1 : 1;
      return b.ultimoAcessoEm.compareTo(a.ultimoAcessoEm);
    });
    _state = _state.copyWith(recentes: atual);
    await _storage.salvar(_state);
    notifyListeners();
  }

  Future<void> removerRecente(String peerId) async {
    final atual = _state.recentes.where((e) => e.id != peerId).toList();
    _state = _state.copyWith(recentes: atual);
    await _storage.salvar(_state);
    notifyListeners();
  }

  Future<String?> ativarPorCnpj({
    required String cnpj,
    required String codigo,
  }) async {
    await inicializar();
    if (!apiConfigurada) {
      return 'Este executável está em modo independente (sem API de licenças configurada).';
    }
    try {
      final res = await http
          .post(
            Uri.parse('$_apiBase/ativacoes'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'cnpj': cnpj.trim(),
              'codigo': codigo.trim(),
              'dispositivo_hash': _state.dispositivoHash,
              'nome_maquina': Platform.localHostname,
              'plataforma': _plataforma,
              'versao_app': kZettiaAppVersion,
            }),
          )
          .timeout(_timeout);

      final body = _decodeMap(res.body);
      if (res.statusCode != 200 || body == null || (body['token'] ?? '').toString().isEmpty) {
        return (body?['title'] ?? 'CPF/CNPJ ou código de ativação não aceito.').toString();
      }

      _state = _state.copyWith(
        tokenLicenca: body['token'].toString(),
        cnpjMascarado: (body['cnpj_mascarado'] ?? '').toString(),
        razaoSocial: (body['razao_social'] ?? '').toString(),
        planoCodigo: (body['plano_codigo'] ?? 'plus').toString(),
        planoNome: (body['plano_nome'] ?? 'Plus').toString(),
        maxConexoes: int.tryParse((body['max_conexoes'] ?? '1').toString()) ?? 1,
        exibePopupPix: body['exibe_popup_pix'] == true,
        validaAte: body['valida_ate']?.toString(),
        fidelidadeAte: body['fidelidade_ate']?.toString(),
        arrependimentoAte: body['arrependimento_ate']?.toString(),
      );
      _conexoesAtivas = int.tryParse((body['conexoes_ativas'] ?? '0').toString()) ?? 0;
      await _storage.salvar(_state);
      notifyListeners();
      return null;
    } catch (_) {
      return 'Não foi possível contatar o servidor de licenças. Verifique sua internet.';
    }
  }

  Future<void> desconectarLicenca() async {
    await inicializar();
    _state = _state.copyWith(limparLicenca: true);
    await _storage.salvar(_state);
    notifyListeners();
  }

  Future<void> atualizarStatus() async {
    if (!apiConfigurada) return;
    try {
      final res = await http
          .post(
            Uri.parse('$_apiBase/licencas/status'),
            headers: _headers(),
            body: jsonEncode({'dispositivo_hash': _state.dispositivoHash}),
          )
          .timeout(_timeout);
      if (res.statusCode != 200) return;
      final body = _decodeMap(res.body);
      if (body == null) return;

      final licenciado = body['licenciado'] == true;
      if (licenciado) {
        _state = _state.copyWith(
          cnpjMascarado: (body['cnpj_mascarado'] ?? '').toString(),
          razaoSocial: (body['razao_social'] ?? '').toString(),
          planoCodigo: (body['plano_codigo'] ?? 'gratuito').toString(),
          planoNome: (body['plano_nome'] ?? 'Gratuito').toString(),
          maxConexoes: int.tryParse((body['max_conexoes'] ?? '1').toString()) ?? 1,
          exibePopupPix: body['exibe_popup_pix'] == true,
          validaAte: body['valida_ate']?.toString(),
          fidelidadeAte: body['fidelidade_ate']?.toString(),
          arrependimentoAte: body['arrependimento_ate']?.toString(),
        );
      } else if (_state.tokenLicenca.isNotEmpty) {
        _state = _state.copyWith(limparLicenca: true);
      }
      _conexoesAtivas = int.tryParse((body['conexoes_ativas'] ?? '0').toString()) ?? 0;
      if (body['meta_vps'] is Map<String, dynamic>) {
        _metaVps = ZettiaMetaVps.fromJson(body['meta_vps'] as Map<String, dynamic>);
      }
      await _storage.salvar(_state);
      notifyListeners();
      if (licenciado) {
        unawaited(obterResumoCliente());
      }
    } catch (_) {
      // Degradação graciosa: mantém cache local sem travar o app.
    }
  }

  /// Consulta faturas e alertas de vencimento/carência 100% dentro do aplicativo.
  Future<ZettiaClienteResumo> obterResumoCliente() async {
    if (!apiConfigurada || _state.tokenLicenca.isEmpty) {
      return const ZettiaClienteResumo();
    }
    try {
      final res = await http
          .get(
            Uri.parse('$_apiBase/cliente/resumo'),
            headers: _headers(),
          )
          .timeout(_timeout);
      if (res.statusCode != 200) return _resumoCliente;
      final body = _decodeMap(res.body);
      if (body == null) return _resumoCliente;

      final faturasRaw = body['faturas'];
      final faturas = <ZettiaFatura>[];
      if (faturasRaw is List) {
        for (final item in faturasRaw) {
          if (item is Map<String, dynamic>) {
            faturas.add(ZettiaFatura.fromJson(item));
          }
        }
      }

      ZettiaFatura? alerta;
      final rawAlerta = body['alerta_vencimento'];
      if (rawAlerta is Map<String, dynamic>) {
        alerta = ZettiaFatura(
          id: int.tryParse((rawAlerta['fatura_id'] ?? '0').toString()) ?? 0,
          numero: (rawAlerta['numero'] ?? '').toString(),
          valorCentavos: int.tryParse((rawAlerta['valor_centavos'] ?? '0').toString()) ?? 0,
          vencimentoEm: (rawAlerta['vencimento_em'] ?? '').toString(),
          status: (rawAlerta['status'] ?? 'aberta').toString(),
        );
      }

      _resumoCliente = ZettiaClienteResumo(
        emCarencia: body['em_carencia'] == true,
        carenciaAte: body['carencia_ate']?.toString(),
        alertaVencimento: alerta,
        faturas: faturas,
      );
      notifyListeners();
    } catch (_) {}
    return _resumoCliente;
  }

  /// Obtém o QR Code PIX (BR Code EMV) de uma fatura da própria empresa licenciada.
  Future<ZettiaPixPayload?> gerarPixFatura(int faturaId) async {
    if (!apiConfigurada || _state.tokenLicenca.isEmpty) return null;
    final res = await http
        .post(
          Uri.parse('$_apiBase/cliente/faturas/$faturaId/pix'),
          headers: _headers(),
          body: '{}',
        )
        .timeout(_timeout);
    if (res.statusCode != 200) return null;
    final body = _decodeMap(res.body);
    if (body == null) return null;
    return ZettiaPixPayload(
      txid: (body['txid'] ?? '').toString(),
      valorCentavos: int.tryParse((body['valor_centavos'] ?? '0').toString()) ?? 0,
      payloadCopiaCola: (body['payload_copia_cola'] ?? '').toString(),
      chavePixMascarada: (body['chave_pix_mascarada'] ?? '').toString(),
      metaVps: _metaVps,
    );
  }

  /// Valida a cota de conexões simultâneas antes de abrir uma nova aba remota.
  /// Regra inegociável: a 1ª conexão ativa gratuita nunca trava em nenhuma plataforma.
  /// RN-07: Em caso de timeout ou erro de rede, permite a conexão (suporte emergencial).
  Future<bool> beforeConnect(BuildContext context, String peerId) async {
    final limpo = peerId.replaceAll(' ', '').trim();
    if (limpo.isEmpty) return false;
    await inicializar();
    unawaited(registrarRecente(limpo));

    if (!apiConfigurada) return true;

    final uuid = 's_${ZettiaStorage.gerarIdAleatorio(8)}';

    if (Platform.isAndroid) {
      // Android só mantém 1 sessão remota ativa por vez: limpa qualquer sessão fantasma antes de iniciar.
      for (final oldPeer in _sessoesPorPeer.keys.toList()) {
        unawaited(_encerrarSessao(oldPeer));
      }
      if (!_state.licenciado && kZettiaPlayStoreFlavor) {
        return true;
      }
      try {
        final res = await http
            .post(
              Uri.parse('$_apiBase/sessoes/iniciar'),
              headers: _headers(),
              body: jsonEncode({
                'sessao_uuid': uuid,
                'dispositivo_hash': _state.dispositivoHash,
                'parceiro_hash': limpo.hashCode.toRadixString(16),
                'plataforma': _plataforma,
                'versao_app': kZettiaAppVersion,
                'substituir_fantasma': true,
              }),
            )
            .timeout(_timeout);
        final body = _decodeMap(res.body);
        if (res.statusCode == 200 && body != null) {
          _sessoesPorPeer[limpo] = ZettiaActiveSession(
            sessaoUuid: uuid,
            peerId: limpo,
            iniciadaEm: DateTime.now().toUtc(),
          );
          _conexoesAtivas = int.tryParse((body['conexoes_ativas'] ?? '1').toString()) ?? 1;
          notifyListeners();
        }
      } catch (_) {}
      // Android gratuito/base sempre permite a conexão ativa única.
      return true;
    }

    // Desktop: reconexão para o mesmo ID encerra a sessão local anterior para não contar em dobro.
    if (_sessoesPorPeer.containsKey(limpo)) {
      await _encerrarSessao(limpo);
    }

    final bool substituirFantasma = !_state.licenciado && _sessoesPorPeer.isEmpty;
    try {
      final res = await http
          .post(
            Uri.parse('$_apiBase/sessoes/iniciar'),
            headers: _headers(),
            body: jsonEncode({
              'sessao_uuid': uuid,
              'dispositivo_hash': _state.dispositivoHash,
              'parceiro_hash': limpo.hashCode.toRadixString(16),
              'plataforma': _plataforma,
              'versao_app': kZettiaAppVersion,
              'substituir_fantasma': substituirFantasma,
            }),
          )
          .timeout(_timeout);

      final body = _decodeMap(res.body);
      if (res.statusCode == 429 && (body?['motivo'] == 'LIMIT_REACHED')) {
        // Regra de ouro: nunca bloqueia a 1ª conexão ativa gratuita por resquício no servidor.
        if (!_state.licenciado && _sessoesPorPeer.isEmpty) {
          return true;
        }
        _conexoesAtivas = int.tryParse((body?['conexoes_ativas'] ?? '${_state.maxConexoes}').toString()) ?? _state.maxConexoes;
        notifyListeners();
        if (context.mounted) {
          await showDialog<void>(
            context: context,
            builder: (_) => ZettiaUpgradeDialog(
              planoAtual: _state.planoNome,
              maxConexoes: _state.maxConexoes,
            ),
          );
        }
        return false;
      }

      if (res.statusCode == 200 && body != null) {
        _sessoesPorPeer[limpo] = ZettiaActiveSession(
          sessaoUuid: uuid,
          peerId: limpo,
          iniciadaEm: DateTime.now().toUtc(),
        );
        _conexoesAtivas = int.tryParse((body['conexoes_ativas'] ?? '1').toString()) ?? _sessoesPorPeer.length;
        notifyListeners();
      }
      return true;
    } catch (_) {
      // RN-07: Nunca bloqueia atendimento por falha momentânea da API.
      return true;
    }
  }

  /// Chamado diretamente pela tela remota mobile (processo único) ao encerrar a sessão.
  Future<void> encerrarSessaoImediata(String peerId) async {
    final limpo = peerId.replaceAll(' ', '').trim();
    if (limpo.isEmpty) return;
    await _encerrarSessao(limpo);
  }

  /// Chamado pela janela remota (`remote_tab_page.dart`) quando uma aba fecha.
  Future<void> notifySessionClosedFromRemoteWindow(String peerId) async {
    final limpo = peerId.replaceAll(' ', '').trim();
    if (limpo.isEmpty) return;
    await _storage.enfileirarFechamento(limpo);
  }

  Future<void> _processarEventosDeFechamento() async {
    if (!apiConfigurada) return;
    final eventos = await _storage.consumirFechamentos();
    if (eventos.isEmpty) return;

    for (final peerId in eventos) {
      await _encerrarSessao(peerId);
    }
  }

  Future<void> _encerrarSessao(String peerId) async {
    final sessao = _sessoesPorPeer.remove(peerId);
    if (sessao == null) return;
    try {
      final res = await http
          .post(
            Uri.parse('$_apiBase/sessoes/encerrar'),
            headers: _headers(),
            body: jsonEncode({
              'sessao_uuid': sessao.sessaoUuid,
              'dispositivo_hash': _state.dispositivoHash,
            }),
          )
          .timeout(_timeout);
      if (res.statusCode != 200) return;
      final body = _decodeMap(res.body);
      if (body == null) return;
      if (body['meta_vps'] is Map<String, dynamic>) {
        _metaVps = ZettiaMetaVps.fromJson(body['meta_vps'] as Map<String, dynamic>);
      }
      _conexoesAtivas = _sessoesPorPeer.length;
      notifyListeners();

      final mostrarModal = !kZettiaPlayStoreFlavor && body['mostrar_modal_pix'] == true && !_state.licenciado;
      final ctx = _mainContext;
      if (mostrarModal && ctx != null && ctx.mounted) {
        final sugerido = int.tryParse((body['valor_sugerido_centavos'] ?? '800').toString()) ?? 800;
        await showDialog<void>(
          context: ctx,
          builder: (_) => ZettiaPixDialog(
            origem: 'app_pos_sessao',
            valorInicialCentavos: sugerido,
          ),
        );
      }
    } catch (_) {}
  }

  Future<void> _enviarHeartbeats() async {
    if (!apiConfigurada || _sessoesPorPeer.isEmpty) return;
    for (final sessao in List<ZettiaActiveSession>.from(_sessoesPorPeer.values)) {
      try {
        await http
            .post(
              Uri.parse('$_apiBase/sessoes/heartbeat'),
              headers: _headers(),
              body: jsonEncode({
                'sessao_uuid': sessao.sessaoUuid,
                'dispositivo_hash': _state.dispositivoHash,
              }),
            )
            .timeout(_timeout);
      } catch (_) {}
    }
  }

  Future<ZettiaMetaVps> obterMetaVps() async {
    if (!apiConfigurada) return _metaVps;
    try {
      final res = await http.get(Uri.parse('$_apiBase/public/meta-vps')).timeout(_timeout);
      if (res.statusCode == 200) {
        final body = _decodeMap(res.body);
        if (body != null) {
          _metaVps = ZettiaMetaVps.fromJson(body);
          notifyListeners();
        }
      }
    } catch (_) {}
    return _metaVps;
  }

  Future<ZettiaPixPayload?> gerarPix({
    required int valorCentavos,
    required String origem,
  }) async {
    await inicializar();
    if (!apiConfigurada) return null;
    final res = await http
        .post(
          Uri.parse('$_apiBase/pix/gerar'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'valor_centavos': valorCentavos,
            'origem': origem,
            'dispositivo_hash': _state.dispositivoHash,
          }),
        )
        .timeout(_timeout);
    if (res.statusCode != 200) return null;
    final body = _decodeMap(res.body);
    if (body == null) return null;
    final meta = ZettiaMetaVps.fromJson(body['meta_vps'] as Map<String, dynamic>?);
    _metaVps = meta;
    notifyListeners();
    return ZettiaPixPayload(
      txid: (body['txid'] ?? '').toString(),
      valorCentavos: int.tryParse((body['valor_centavos'] ?? '$valorCentavos').toString()) ?? valorCentavos,
      payloadCopiaCola: (body['payload_copia_cola'] ?? '').toString(),
      chavePixMascarada: (body['chave_pix_mascarada'] ?? '').toString(),
      metaVps: meta,
    );
  }

  Map<String, dynamic>? _decodeMap(String raw) {
    try {
      final decoded = jsonDecode(raw);
      return decoded is Map<String, dynamic> ? decoded : null;
    } catch (_) {
      return null;
    }
  }
}
