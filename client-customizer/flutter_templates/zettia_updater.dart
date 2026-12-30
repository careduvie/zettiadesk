// [Zettiadesk-Applied] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_hbb/models/platform_model.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';

import 'zettia_license_service.dart';

/// Implementação incremental SHA-256 (FIPS 180-4) em Dart puro — sem novas dependências no pubspec.lock.
class _ZettiaSha256 {
  static const List<int> _k = <int>[
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ];

  int _h0 = 0x6a09e667;
  int _h1 = 0xbb67ae85;
  int _h2 = 0x3c6ef372;
  int _h3 = 0xa54ff53a;
  int _h4 = 0x510e527f;
  int _h5 = 0x9b05688c;
  int _h6 = 0x1f83d9ab;
  int _h7 = 0x5be0cd19;

  final Uint8List _buffer = Uint8List(64);
  final Uint32List _w = Uint32List(64);
  int _bufferLen = 0;
  int _totalBytes = 0;

  static int _rotr(int x, int n) => ((x >>> n) | (x << (32 - n))) & 0xffffffff;

  void add(List<int> data) {
    var offset = 0;
    var remaining = data.length;
    _totalBytes += remaining;

    while (remaining > 0) {
      final take = remaining < (64 - _bufferLen) ? remaining : (64 - _bufferLen);
      _buffer.setRange(_bufferLen, _bufferLen + take, data, offset);
      _bufferLen += take;
      offset += take;
      remaining -= take;
      if (_bufferLen == 64) {
        _processBlock(_buffer);
        _bufferLen = 0;
      }
    }
  }

  void _processBlock(Uint8List block) {
    final view = ByteData.sublistView(block);
    for (var i = 0; i < 16; i++) {
      _w[i] = view.getUint32(i * 4, Endian.big);
    }
    for (var i = 16; i < 64; i++) {
      final w15 = _w[i - 15];
      final w2 = _w[i - 2];
      final s0 = (_rotr(w15, 7) ^ _rotr(w15, 18) ^ (w15 >>> 3)) & 0xffffffff;
      final s1 = (_rotr(w2, 17) ^ _rotr(w2, 19) ^ (w2 >>> 10)) & 0xffffffff;
      _w[i] = (_w[i - 16] + s0 + _w[i - 7] + s1) & 0xffffffff;
    }

    var a = _h0;
    var b = _h1;
    var c = _h2;
    var d = _h3;
    var e = _h4;
    var f = _h5;
    var g = _h6;
    var h = _h7;

    for (var i = 0; i < 64; i++) {
      final s1 = (_rotr(e, 6) ^ _rotr(e, 11) ^ _rotr(e, 25)) & 0xffffffff;
      final ch = ((e & f) ^ ((~e & 0xffffffff) & g)) & 0xffffffff;
      final temp1 = (h + s1 + ch + _k[i] + _w[i]) & 0xffffffff;
      final s0 = (_rotr(a, 2) ^ _rotr(a, 13) ^ _rotr(a, 22)) & 0xffffffff;
      final maj = ((a & b) ^ (a & c) ^ (b & c)) & 0xffffffff;
      final temp2 = (s0 + maj) & 0xffffffff;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) & 0xffffffff;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) & 0xffffffff;
    }

    _h0 = (_h0 + a) & 0xffffffff;
    _h1 = (_h1 + b) & 0xffffffff;
    _h2 = (_h2 + c) & 0xffffffff;
    _h3 = (_h3 + d) & 0xffffffff;
    _h4 = (_h4 + e) & 0xffffffff;
    _h5 = (_h5 + f) & 0xffffffff;
    _h6 = (_h6 + g) & 0xffffffff;
    _h7 = (_h7 + h) & 0xffffffff;
  }

  String digestHex() {
    final bitLen = _totalBytes * 8;
    final padZeros = (_bufferLen < 56) ? (55 - _bufferLen) : (119 - _bufferLen);
    final tail = Uint8List(1 + padZeros + 8);
    tail[0] = 0x80;
    final lenView = ByteData.sublistView(tail, tail.length - 8);
    lenView.setUint32(0, (bitLen ~/ 0x100000000) & 0xffffffff, Endian.big);
    lenView.setUint32(4, bitLen & 0xffffffff, Endian.big);

    var offset = 0;
    var remaining = tail.length;
    while (remaining > 0) {
      final take = remaining < (64 - _bufferLen) ? remaining : (64 - _bufferLen);
      _buffer.setRange(_bufferLen, _bufferLen + take, tail, offset);
      _bufferLen += take;
      offset += take;
      remaining -= take;
      if (_bufferLen == 64) {
        _processBlock(_buffer);
        _bufferLen = 0;
      }
    }

    final words = <int>[_h0, _h1, _h2, _h3, _h4, _h5, _h6, _h7];
    return words.map((w) => w.toRadixString(16).padLeft(8, '0')).join();
  }
}

/// Atualizador automático em 1 clique com verificação obrigatória SHA-256 (Windows, Linux e Android direto).
class ZettiaUpdater {
  static const String kAllowedDownloadPrefix = 'https://desk.zettia.com.br/downloads/';
  static const String kSha256SumsUrl = 'https://desk.zettia.com.br/downloads/SHA256SUMS.txt';

  static Future<String?> baixarEAtualizar(
    ZettiaUpdateInfo upd,
    void Function(double? progresso, String status) onProgresso,
  ) async {
    if (!upd.downloadUrl.startsWith(kAllowedDownloadPrefix)) {
      return 'URL de atualização inválida ou não oficial.';
    }

    // Android APK direto: abre o download no gerenciador nativo do sistema (sem REQUEST_INSTALL_PACKAGES).
    if (Platform.isAndroid) {
      final ok = await launchUrl(
        Uri.parse(upd.downloadUrl),
        mode: LaunchMode.externalApplication,
      );
      return ok ? null : 'Não foi possível abrir o download no navegador.';
    }

    if (!Platform.isWindows && !Platform.isLinux) {
      await launchUrl(Uri.parse(upd.downloadUrl), mode: LaunchMode.externalApplication);
      return null;
    }

    final assetName = Platform.isWindows ? 'zettiadesk.exe' : 'zettiadesk.deb';
    final ext = Platform.isWindows ? 'exe' : 'deb';
    final sep = Platform.pathSeparator;
    final destPath = '${Directory.systemTemp.path}${sep}zettiadesk-update-b${upd.buildNumber}.$ext';

    http.Client? client;
    IOSink? sink;
    try {
      onProgresso(null, 'Obtendo checksum SHA-256 oficial...');
      final sumsRes = await http
          .get(Uri.parse(kSha256SumsUrl))
          .timeout(const Duration(seconds: 10));
      if (sumsRes.statusCode != 200) {
        return 'Falha ao consultar SHA256SUMS.txt (HTTP ${sumsRes.statusCode}).';
      }
      final expectedHash = _extrairHashEsperado(sumsRes.body, assetName);
      if (expectedHash == null) {
        return 'Hash SHA-256 de $assetName não encontrado no manifesto oficial.';
      }

      onProgresso(0, 'Conectando para baixar $assetName...');
      client = http.Client();
      final req = http.Request('GET', Uri.parse(upd.downloadUrl));
      final streamed = await client.send(req).timeout(const Duration(seconds: 20));
      if (streamed.statusCode != 200) {
        return 'Falha no download da atualização (HTTP ${streamed.statusCode}).';
      }

      final total = streamed.contentLength ?? 0;
      var received = 0;
      final hasher = _ZettiaSha256();
      final tempFile = File(destPath);
      if (await tempFile.exists()) {
        await tempFile.delete();
      }
      sink = tempFile.openWrite();

      await for (final chunk in streamed.stream.timeout(const Duration(seconds: 60))) {
        sink.add(chunk);
        hasher.add(chunk);
        received += chunk.length;
        if (total > 0) {
          final pct = received / total;
          final mb = (received / (1024 * 1024)).toStringAsFixed(1);
          final totalMb = (total / (1024 * 1024)).toStringAsFixed(1);
          onProgresso(pct.clamp(0.0, 1.0), 'Baixando atualização ($mb / $totalMb MB)...');
        } else {
          final mb = (received / (1024 * 1024)).toStringAsFixed(1);
          onProgresso(null, 'Baixando atualização ($mb MB)...');
        }
      }

      await sink.flush();
      await sink.close();
      sink = null;

      onProgresso(1.0, 'Verificando integridade SHA-256...');
      final actualHash = hasher.digestHex();
      if (actualHash != expectedHash) {
        if (await tempFile.exists()) {
          await tempFile.delete();
        }
        return 'Falha de segurança: hash SHA-256 do arquivo baixado não confere.';
      }

      if (Platform.isWindows) {
        final instalado = await bind.mainIsInstalled();
        if (instalado) {
          onProgresso(1.0, 'Iniciando atualizador (aprove o UAC do Windows)...');
          final currentExe = Platform.resolvedExecutable;
          final currentFile = File(currentExe);
          final oldMtimeIso = await currentFile.exists()
              ? (await currentFile.lastModified()).toUtc().toIso8601String()
              : '';
          final escapedDest = destPath.replaceAll("'", "''");
          final res = await Process.run(
            'powershell',
            [
              '-NoProfile',
              '-WindowStyle',
              'Hidden',
              '-Command',
              "Start-Process -FilePath '$escapedDest' -ArgumentList '--update' -Verb RunAs",
            ],
          );
          if (res.exitCode != 0) {
            return 'Atualização cancelada ou sem permissão de administrador (UAC).';
          }
          onProgresso(1.0, 'Aplicando atualização... o ZettiaDesk reabrirá automaticamente.');
          final escapedCurrentExe = currentExe.replaceAll("'", "''");
          final escapedOldMtime = oldMtimeIso.replaceAll("'", "''");
          final watcherScript = '''
\$targetPid = $pid
\$installedExe = '$escapedCurrentExe'
\$destPath = '$escapedDest'
\$oldMtimeStr = '$escapedOldMtime'
\$deadline = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt \$deadline) {
  if (-not (Get-Process -Id \$targetPid -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 300
}
if (Get-Process -Id \$targetPid -ErrorAction SilentlyContinue) { exit 0 }
\$oldDt = [DateTime]::MinValue
if (\$oldMtimeStr -ne '') {
  try { \$oldDt = [DateTime]::Parse(\$oldMtimeStr, \$null, [System.Globalization.DateTimeStyles]::RoundtripKind) } catch {}
}
\$updDeadline = (Get-Date).AddSeconds(30)
while ((Get-Date) -lt \$updDeadline) {
  \$updRunning = Get-Process -ErrorAction SilentlyContinue | Where-Object { \$_.ProcessName -like 'zettiadesk-update-*' }
  \$fileUpdated = \$false
  if ((Test-Path -LiteralPath \$installedExe) -and \$oldDt -ne [DateTime]::MinValue) {
    try {
      if ((Get-Item -LiteralPath \$installedExe).LastWriteTimeUtc -gt \$oldDt) { \$fileUpdated = \$true }
    } catch {}
  }
  if (\$fileUpdated -and -not \$updRunning) { break }
  if (-not \$updRunning -and (Get-Date) -gt \$updDeadline.AddSeconds(-25)) { break }
  Start-Sleep -Milliseconds 500
}
Start-Sleep -Seconds 3
\$gui = Get-Process -Name 'zettiadesk' -ErrorAction SilentlyContinue | Where-Object { \$_.MainWindowHandle -ne 0 }
if (-not \$gui -and (Test-Path -LiteralPath \$installedExe)) {
  Start-Process -FilePath \$installedExe
}
Remove-Item -LiteralPath \$destPath -Force -ErrorAction SilentlyContinue
''';
          await Process.start(
            'powershell',
            [
              '-NoProfile',
              '-WindowStyle',
              'Hidden',
              '-EncodedCommand',
              _encodePsUtf16Le(watcherScript),
            ],
            mode: ProcessStartMode.detached,
          );
          await Future<void>.delayed(const Duration(seconds: 30));
          return 'Atualização iniciada em segundo plano. Caso a janela não reabra automaticamente, abra o ZettiaDesk novamente.';
        } else {
          final portableExe = (Platform.environment['ZETTIA_PORTABLE_EXE'] ?? '').trim();
          final canReplacePortable = portableExe.isNotEmpty &&
              portableExe.toLowerCase().endsWith('.exe') &&
              portableExe.toLowerCase() != destPath.toLowerCase() &&
              await File(portableExe).exists();
          if (canReplacePortable) {
            onProgresso(1.0, 'Substituindo executável portátil e reabrindo...');
            final escapedSrc = destPath.replaceAll("'", "''");
            final escapedDst = portableExe.replaceAll("'", "''");
            final replaceScript = '''
\$targetPid = $pid
\$src = '$escapedSrc'
\$dst = '$escapedDst'
\$deadline = (Get-Date).AddSeconds(15)
while ((Get-Date) -lt \$deadline) {
  if (-not (Get-Process -Id \$targetPid -ErrorAction SilentlyContinue)) { break }
  Start-Sleep -Milliseconds 250
}
Start-Sleep -Milliseconds 400
\$copied = \$false
for (\$i = 0; \$i -lt 10; \$i++) {
  try {
    Copy-Item -LiteralPath \$src -Destination \$dst -Force -ErrorAction Stop
    \$copied = \$true
    break
  } catch {
    Start-Sleep -Milliseconds 500
  }
}
if (\$copied) {
  Remove-Item -LiteralPath \$src -Force -ErrorAction SilentlyContinue
  Start-Process -FilePath \$dst
} else {
  Start-Process -FilePath \$src
}
''';
            await Process.start(
              'powershell',
              [
                '-NoProfile',
                '-WindowStyle',
                'Hidden',
                '-EncodedCommand',
                _encodePsUtf16Le(replaceScript),
              ],
              mode: ProcessStartMode.detached,
            );
            await Future<void>.delayed(const Duration(milliseconds: 250));
            exit(0);
          } else {
            onProgresso(1.0, 'Abrindo nova versão portátil...');
            await Process.start(destPath, const [], mode: ProcessStartMode.detached);
            await Future<void>.delayed(const Duration(milliseconds: 500));
            exit(0);
          }
        }
      }

      if (Platform.isLinux) {
        onProgresso(1.0, 'Instalando pacote .deb (confirme sua senha)...');
        await Process.run('chmod', ['0644', destPath]);
        final res = await Process.run('pkexec', ['apt-get', 'install', '-y', destPath]);
        if (res.exitCode == 0) {
          await Process.start('zettiadesk', const [], mode: ProcessStartMode.detached);
          await Future<void>.delayed(const Duration(milliseconds: 500));
          exit(0);
        }
        return 'Não foi possível concluir automaticamente via pkexec. Execute: sudo apt install -y $destPath';
      }

      return null;
    } catch (e) {
      return 'Erro ao atualizar: $e';
    } finally {
      try {
        await sink?.close();
      } catch (_) {}
      client?.close();
    }
  }

  static String _encodePsUtf16Le(String script) {
    final units = script.codeUnits;
    final bytes = Uint8List(units.length * 2);
    for (var i = 0; i < units.length; i++) {
      bytes[i * 2] = units[i] & 0xff;
      bytes[i * 2 + 1] = (units[i] >> 8) & 0xff;
    }
    return base64Encode(bytes);
  }

  static String? _extrairHashEsperado(String sumsContent, String assetName) {
    for (final line in LineSplitter.split(sumsContent)) {
      final trimmed = line.trim();
      if (trimmed.isEmpty) continue;
      final parts = trimmed.split(RegExp(r'\s+'));
      if (parts.length >= 2) {
        final hash = parts[0].toLowerCase();
        final file = parts[1].replaceFirst(RegExp(r'^\*'), '');
        if (file == assetName && RegExp(r'^[a-f0-9]{64}$').hasMatch(hash)) {
          return hash;
        }
      }
    }
    return null;
  }
}
