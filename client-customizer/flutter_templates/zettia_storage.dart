// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:path_provider/path_provider.dart';

class ZettiaRecentPeer {
  final String id;
  final String apelido;
  final bool favorito;
  final String ultimoAcessoEm;

  const ZettiaRecentPeer({
    required this.id,
    this.apelido = '',
    this.favorito = false,
    required this.ultimoAcessoEm,
  });

  ZettiaRecentPeer copyWith({
    String? apelido,
    bool? favorito,
    String? ultimoAcessoEm,
  }) {
    return ZettiaRecentPeer(
      id: id,
      apelido: apelido ?? this.apelido,
      favorito: favorito ?? this.favorito,
      ultimoAcessoEm: ultimoAcessoEm ?? this.ultimoAcessoEm,
    );
  }

  Map<String, dynamic> toJson() => {
        'id': id,
        'apelido': apelido,
        'favorito': favorito,
        'ultimo_acesso_em': ultimoAcessoEm,
      };

  factory ZettiaRecentPeer.fromJson(Map<String, dynamic> json) {
    return ZettiaRecentPeer(
      id: (json['id'] ?? '').toString(),
      apelido: (json['apelido'] ?? '').toString(),
      favorito: json['favorito'] == true,
      ultimoAcessoEm: (json['ultimo_acesso_em'] ?? '').toString(),
    );
  }
}

class ZettiaLocalState {
  final String dispositivoHash;
  final String tokenLicenca;
  final String cnpjMascarado;
  final String razaoSocial;
  final String planoCodigo;
  final String planoNome;
  final int maxConexoes;
  final bool exibePopupPix;
  final String? validaAte;
  final String? fidelidadeAte;
  final String? arrependimentoAte;
  final List<ZettiaRecentPeer> recentes;

  const ZettiaLocalState({
    required this.dispositivoHash,
    this.tokenLicenca = '',
    this.cnpjMascarado = '',
    this.razaoSocial = '',
    this.planoCodigo = 'gratuito',
    this.planoNome = 'Gratuito',
    this.maxConexoes = 1,
    this.exibePopupPix = true,
    this.validaAte,
    this.fidelidadeAte,
    this.arrependimentoAte,
    this.recentes = const [],
  });

  bool get licenciado => tokenLicenca.isNotEmpty && planoCodigo != 'gratuito';

  ZettiaLocalState copyWith({
    String? dispositivoHash,
    String? tokenLicenca,
    String? cnpjMascarado,
    String? razaoSocial,
    String? planoCodigo,
    String? planoNome,
    int? maxConexoes,
    bool? exibePopupPix,
    String? validaAte,
    String? fidelidadeAte,
    String? arrependimentoAte,
    List<ZettiaRecentPeer>? recentes,
    bool limparLicenca = false,
  }) {
    return ZettiaLocalState(
      dispositivoHash: dispositivoHash ?? this.dispositivoHash,
      tokenLicenca: limparLicenca ? '' : (tokenLicenca ?? this.tokenLicenca),
      cnpjMascarado: limparLicenca ? '' : (cnpjMascarado ?? this.cnpjMascarado),
      razaoSocial: limparLicenca ? '' : (razaoSocial ?? this.razaoSocial),
      planoCodigo: limparLicenca ? 'gratuito' : (planoCodigo ?? this.planoCodigo),
      planoNome: limparLicenca ? 'Gratuito' : (planoNome ?? this.planoNome),
      maxConexoes: limparLicenca ? 1 : (maxConexoes ?? this.maxConexoes),
      exibePopupPix: limparLicenca ? true : (exibePopupPix ?? this.exibePopupPix),
      validaAte: limparLicenca ? null : (validaAte ?? this.validaAte),
      fidelidadeAte: limparLicenca ? null : (fidelidadeAte ?? this.fidelidadeAte),
      arrependimentoAte: limparLicenca ? null : (arrependimentoAte ?? this.arrependimentoAte),
      recentes: recentes ?? this.recentes,
    );
  }

  Map<String, dynamic> toJson() => {
        'dispositivo_hash': dispositivoHash,
        'token_licenca': tokenLicenca,
        'cnpj_mascarado': cnpjMascarado,
        'razao_social': razaoSocial,
        'plano_codigo': planoCodigo,
        'plano_nome': planoNome,
        'max_conexoes': maxConexoes,
        'exibe_popup_pix': exibePopupPix,
        'valida_ate': validaAte,
        'fidelidade_ate': fidelidadeAte,
        'arrependimento_ate': arrependimentoAte,
        'recentes': recentes.map((e) => e.toJson()).toList(),
      };

  factory ZettiaLocalState.fromJson(Map<String, dynamic> json) {
    final rawRecentes = json['recentes'];
    final lista = <ZettiaRecentPeer>[];
    if (rawRecentes is List) {
      for (final item in rawRecentes) {
        if (item is Map<String, dynamic>) {
          final peer = ZettiaRecentPeer.fromJson(item);
          if (peer.id.isNotEmpty) lista.add(peer);
        }
      }
    }
    return ZettiaLocalState(
      dispositivoHash: (json['dispositivo_hash'] ?? '').toString(),
      tokenLicenca: (json['token_licenca'] ?? '').toString(),
      cnpjMascarado: (json['cnpj_mascarado'] ?? '').toString(),
      razaoSocial: (json['razao_social'] ?? '').toString(),
      planoCodigo: (json['plano_codigo'] ?? 'gratuito').toString(),
      planoNome: (json['plano_nome'] ?? 'Gratuito').toString(),
      maxConexoes: int.tryParse((json['max_conexoes'] ?? '1').toString()) ?? 1,
      exibePopupPix: json['exibe_popup_pix'] != false,
      validaAte: json['valida_ate']?.toString(),
      fidelidadeAte: json['fidelidade_ate']?.toString(),
      arrependimentoAte: json['arrependimento_ate']?.toString(),
      recentes: lista,
    );
  }
}

class ZettiaStorage {
  static const _stateFileName = 'zettiadesk_state.json';
  static const _eventsFileName = 'zettiadesk_closed_events.json';

  Future<File> _stateFile() async {
    final dir = await getApplicationSupportDirectory();
    await dir.create(recursive: true);
    return File('${dir.path}${Platform.pathSeparator}$_stateFileName');
  }

  Future<File> _eventsFile() async {
    final dir = await getApplicationSupportDirectory();
    await dir.create(recursive: true);
    return File('${dir.path}${Platform.pathSeparator}$_eventsFileName');
  }

  static String gerarIdAleatorio([int bytes = 16]) {
    final rng = Random.secure();
    final buf = StringBuffer();
    for (var i = 0; i < bytes; i++) {
      buf.write(rng.nextInt(256).toRadixString(16).padLeft(2, '0'));
    }
    return buf.toString();
  }

  Future<ZettiaLocalState> carregar() async {
    try {
      final file = await _stateFile();
      if (await file.exists()) {
        final decoded = jsonDecode(await file.readAsString());
        if (decoded is Map<String, dynamic>) {
          var state = ZettiaLocalState.fromJson(decoded);
          if (state.dispositivoHash.isEmpty) {
            state = state.copyWith(dispositivoHash: gerarIdAleatorio());
            await salvar(state);
          }
          return state;
        }
      }
    } catch (_) {}

    final novo = ZettiaLocalState(dispositivoHash: gerarIdAleatorio());
    await salvar(novo);
    return novo;
  }

  Future<void> salvar(ZettiaLocalState state) async {
    try {
      final file = await _stateFile();
      await file.writeAsString(jsonEncode(state.toJson()), flush: true);
    } catch (_) {}
  }

  /// Fila leve baseada em arquivo para notificar a janela principal quando uma aba remota fecha.
  Future<void> enfileirarFechamento(String peerId) async {
    try {
      final file = await _eventsFile();
      final lista = <String>[];
      if (await file.exists()) {
        final decoded = jsonDecode(await file.readAsString());
        if (decoded is List) {
          lista.addAll(decoded.map((e) => e.toString()));
        }
      }
      lista.add(peerId);
      await file.writeAsString(jsonEncode(lista), flush: true);
    } catch (_) {}
  }

  Future<List<String>> consumirFechamentos() async {
    try {
      final file = await _eventsFile();
      if (!await file.exists()) return const [];
      final raw = await file.readAsString();
      await file.writeAsString('[]', flush: true);
      final decoded = jsonDecode(raw);
      if (decoded is List) {
        return decoded.map((e) => e.toString()).where((e) => e.isNotEmpty).toList();
      }
    } catch (_) {}
    return const [];
  }
}
