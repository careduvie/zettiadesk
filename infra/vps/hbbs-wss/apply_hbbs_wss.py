#!/usr/bin/env python3
# [Zettiadesk-HBBS-WSS] Modificado por Zettia (desk.zettia.com.br) em 2026-12 — Licenciado sob GNU AGPL-3.0
"""Aplica suporte completo a RegisterPk + heartbeat + roteamento bidirecional via WSS em hbbs 1.1.16."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARKER = "// [Zettiadesk-HBBS-WSS]"


class PatchError(RuntimeError):
    """Erro explícito quando alguma âncora esperada do rustdesk-server 1.1.16 não é encontrada."""


def _replace_once(content: str, pattern: str, replacement: str, label: str, flags: int = 0) -> str:
    matches = list(re.finditer(pattern, content, flags=flags))
    if len(matches) != 1:
        raise PatchError(
            f"Âncora '{label}' deveria ocorrer exatamente 1 vez, mas ocorreu {len(matches)} vez(es)."
        )
    start, end = matches[0].span()
    return content[:start] + replacement + content[end:]


def patch_rendezvous_server(path: Path) -> bool:
    """Aplica patch idempotente em src/rendezvous_server.rs. Retorna True se modificou o arquivo."""
    content = path.read_text(encoding="utf-8")
    if MARKER in content:
        return False

    # 1) AtomicU64 + contador de conexões WSS
    content = _replace_once(
        content,
        r"sync::atomic::\{AtomicBool, AtomicUsize, Ordering\},",
        f"{MARKER}\n    sync::atomic::{{AtomicBool, AtomicU64, AtomicUsize, Ordering}},",
        "use_atomic",
    )
    content = _replace_once(
        content,
        r"static ALWAYS_USE_RELAY: AtomicBool = AtomicBool::new\(false\);",
        (
            "static ALWAYS_USE_RELAY: AtomicBool = AtomicBool::new(false);\n"
            f"{MARKER}\n"
            "static WS_CONN_SEQ: AtomicU64 = AtomicU64::new(1);\n"
            "const WS_HEARTBEAT_SEC: u64 = 15;\n"
            "const WS_IDLE_TIMEOUT_SEC: u64 = 45;"
        ),
        "ws_constants",
    )

    # 2) Mapa ws_peers em RendezvousServer
    content = _replace_once(
        content,
        r"pub struct RendezvousServer \{\s*\n\s*tcp_punch: Arc<Mutex<HashMap<SocketAddr, Sink>>>,",
        (
            "pub struct RendezvousServer {\n"
            "    tcp_punch: Arc<Mutex<HashMap<SocketAddr, Sink>>>,\n"
            f"    {MARKER}\n"
            "    ws_peers: Arc<Mutex<HashMap<String, (u64, mpsc::UnboundedSender<Bytes>)>>>,"
        ),
        "struct_ws_peers",
    )
    content = _replace_once(
        content,
        r"tcp_punch: Arc::new\(Mutex::new\(HashMap::new\(\)\)\),",
        (
            "tcp_punch: Arc::new(Mutex::new(HashMap::new())),\n"
            "            ws_peers: Arc::new(Mutex::new(HashMap::new())),"
        ),
        "init_ws_peers",
    )

    # 3) RequestRelay em handle_tcp: entrega via WSS se alvo estiver em ws_peers
    content = _replace_once(
        content,
        r"if let Some\(peer\) = self\.pm\.get_in_memory\(&rf\.id\)\.await \{\s*\n"
        r"\s*let mut msg_out = RendezvousMessage::new\(\);\s*\n"
        r"\s*rf\.socket_addr = AddrMangle::encode\(addr\)\.into\(\);\s*\n"
        r"\s*msg_out\.set_request_relay\(rf\);\s*\n"
        r"\s*let peer_addr = peer\.read\(\)\.await\.socket_addr;\s*\n"
        r"\s*self\.tx\.send\(Data::Msg\(msg_out\.into\(\), peer_addr\)\)\.ok\(\);\s*\n"
        r"\s*\}",
        (
            "let target_id = rf.id.clone();\n"
            "                    if let Some(peer) = self.pm.get_in_memory(&target_id).await {\n"
            "                        let mut msg_out = RendezvousMessage::new();\n"
            "                        rf.socket_addr = AddrMangle::encode(addr).into();\n"
            "                        msg_out.set_request_relay(rf);\n"
            "                        let peer_addr = peer.read().await.socket_addr;\n"
            f"                        {MARKER}\n"
            "                        self.send_to_peer(&target_id, peer_addr, msg_out).await;\n"
            "                    }"
        ),
        "handle_tcp_request_relay",
    )

    # 4) handle_punch_hole_request: considera peer WS online e força relay (sem punch direto)
    content = _replace_once(
        content,
        r"if let Some\(peer\) = self\.pm\.get\(&id\)\.await \{\s*\n"
        r"\s*let \(elapsed, peer_addr\) = \{\s*\n"
        r"\s*let r = peer\.read\(\)\.await;\s*\n"
        r"\s*\(r\.last_reg_time\.elapsed\(\)\.as_millis\(\) as i64, r\.socket_addr\)\s*\n"
        r"\s*\};\s*\n"
        r"\s*if elapsed >= REG_TIMEOUT \{",
        (
            "let target_is_ws = self.ws_peers.lock().await.contains_key(&id);\n"
            "        if let Some(peer) = self.pm.get(&id).await {\n"
            "            let (elapsed, peer_addr) = {\n"
            "                let r = peer.read().await;\n"
            "                (r.last_reg_time.elapsed().as_millis() as i64, r.socket_addr)\n"
            "            };\n"
            f"            {MARKER}\n"
            "            if elapsed >= REG_TIMEOUT && !target_is_ws {"
        ),
        "punch_hole_online_ws",
    )
    content = _replace_once(
        content,
        r"if ALWAYS_USE_RELAY\.load\(Ordering::SeqCst\) \|\| \(peer_is_lan \^ is_lan\) \{",
        f"{MARKER}\n            if ALWAYS_USE_RELAY.load(Ordering::SeqCst) || ws || target_is_ws || (peer_is_lan ^ is_lan) {{",
        "punch_hole_force_relay_ws",
    )
    content = _replace_once(
        content,
        r"let same_intranet: bool = !ws",
        "let same_intranet: bool = !ws && !target_is_ws",
        "punch_hole_same_intranet_ws",
    )

    # 5) handle_online_request: peers em ws_peers também contam como online
    content = _replace_once(
        content,
        r"if elapsed < REG_TIMEOUT \{\s*\n\s*states\[states_idx\] \|= 0x01 << bit_idx;\s*\n\s*\}",
        (
            f"{MARKER}\n"
            "                if elapsed < REG_TIMEOUT || self.ws_peers.lock().await.contains_key(peer_id) {\n"
            "                    states[states_idx] |= 0x01 << bit_idx;\n"
            "                }"
        ),
        "online_request_ws",
    )

    # 6) Helper send_to_peer + roteamento em handle_tcp_punch_hole_request e handle_udp_punch_hole_request
    content = _replace_once(
        content,
        r"#\[inline\]\s*\n\s*async fn handle_tcp_punch_hole_request\(",
        (
            f"{MARKER}\n"
            "    #[inline]\n"
            "    async fn send_to_peer(&self, peer_id: &str, peer_addr: SocketAddr, msg: RendezvousMessage) {\n"
            "        let ws_tx = self.ws_peers.lock().await.get(peer_id).map(|(_, tx)| tx.clone());\n"
            "        if let Some(tx) = ws_tx {\n"
            "            if let Ok(bytes) = msg.write_to_bytes() {\n"
            "                if tx.send(Bytes::from(bytes)).is_ok() {\n"
            "                    return;\n"
            "                }\n"
            "            }\n"
            "        }\n"
            "        self.tx.send(Data::Msg(msg.into(), peer_addr)).ok();\n"
            "    }\n\n"
            "    #[inline]\n"
            "    async fn handle_ws_register_pk(\n"
            "        &mut self,\n"
            "        rk: RegisterPk,\n"
            "        addr: SocketAddr,\n"
            "    ) -> (RendezvousMessage, Option<(String, LockPeer)>) {\n"
            "        let make_res = |res: register_pk_response::Result| {\n"
            "            let mut msg_out = RendezvousMessage::new();\n"
            "            msg_out.set_register_pk_response(RegisterPkResponse {\n"
            "                result: res.into(),\n"
            "                keep_alive: (WS_HEARTBEAT_SEC * 2) as i32,\n"
            "                ..Default::default()\n"
            "            });\n"
            "            msg_out\n"
            "        };\n"
            "        if rk.uuid.is_empty() || rk.pk.is_empty() {\n"
            "            return (make_res(register_pk_response::Result::SERVER_ERROR), None);\n"
            "        }\n"
            "        let id = rk.id;\n"
            "        let ip = try_into_v4(addr).ip().to_string();\n"
            "        if id.len() < 6 {\n"
            "            return (make_res(UUID_MISMATCH), None);\n"
            "        } else if !self.check_ip_blocker(&ip, &id).await {\n"
            "            return (make_res(TOO_FREQUENT), None);\n"
            "        }\n"
            "        let peer = self.pm.get_or(&id).await;\n"
            "        let (changed, ip_changed) = {\n"
            "            let peer_r = peer.read().await;\n"
            "            if peer_r.uuid.is_empty() {\n"
            "                (true, false)\n"
            "            } else {\n"
            "                if peer_r.uuid == rk.uuid {\n"
            "                    if peer_r.info.ip != ip && peer_r.pk != rk.pk {\n"
            "                        log::warn!(\"Peer {} ws ip/pk mismatch\", id);\n"
            "                        return (make_res(UUID_MISMATCH), None);\n"
            "                    }\n"
            "                } else {\n"
            "                    log::warn!(\"Peer {} ws uuid mismatch\", id);\n"
            "                    return (make_res(UUID_MISMATCH), None);\n"
            "                }\n"
            "                let ip_changed = peer_r.info.ip != ip;\n"
            "                (peer_r.uuid != rk.uuid || peer_r.pk != rk.pk || ip_changed, ip_changed)\n"
            "            }\n"
            "        };\n"
            "        let mut req_pk = peer.read().await.reg_pk;\n"
            "        if req_pk.1.elapsed().as_secs() > 6 {\n"
            "            req_pk.0 = 0;\n"
            "        } else if req_pk.0 > 4 {\n"
            "            return (make_res(TOO_FREQUENT), None);\n"
            "        }\n"
            "        req_pk.0 += 1;\n"
            "        req_pk.1 = Instant::now();\n"
            "        peer.write().await.reg_pk = req_pk;\n"
            "        if ip_changed {\n"
            "            let mut lock = IP_CHANGES.lock().await;\n"
            "            if let Some((tm, ips)) = lock.get_mut(&id) {\n"
            "                if tm.elapsed().as_secs() > IP_CHANGE_DUR {\n"
            "                    *tm = Instant::now();\n"
            "                    ips.clear();\n"
            "                    ips.insert(ip.clone(), 1);\n"
            "                } else if let Some(v) = ips.get_mut(&ip) {\n"
            "                    *v += 1;\n"
            "                } else {\n"
            "                    ips.insert(ip.clone(), 1);\n"
            "                }\n"
            "            } else {\n"
            "                lock.insert(id.clone(), (Instant::now(), HashMap::from([(ip.clone(), 1)])));\n"
            "            }\n"
            "        }\n"
            "        if changed {\n"
            "            self.pm.update_pk(id.clone(), peer.clone(), addr, rk.uuid, rk.pk, ip).await;\n"
            "        } else {\n"
            "            let mut w = peer.write().await;\n"
            "            w.socket_addr = addr;\n"
            "            w.last_reg_time = Instant::now();\n"
            "        }\n"
            "        log::info!(\"ws register_pk ok: {} ({})\", id, addr);\n"
            "        (make_res(register_pk_response::Result::OK), Some((id, peer)))\n"
            "    }\n\n"
            "    #[inline]\n"
            "    async fn handle_tcp_punch_hole_request("
        ),
        "insert_ws_helpers",
    )

    content = _replace_once(
        content,
        r"let \(msg, to_addr\) = self\.handle_punch_hole_request\(addr, ph, key, ws\)\.await\?;\s*\n"
        r"\s*if let Some\(addr\) = to_addr \{\s*\n"
        r"\s*self\.tx\.send\(Data::Msg\(msg\.into\(\), addr\)\)\?;\s*\n"
        r"\s*\} else \{\s*\n"
        r"\s*self\.send_to_tcp_sync\(msg, addr\)\.await\?;\s*\n"
        r"\s*\}",
        (
            "let target_id = ph.id.clone();\n"
            "        let (msg, to_addr) = self.handle_punch_hole_request(addr, ph, key, ws).await?;\n"
            "        if let Some(peer_addr) = to_addr {\n"
            "            self.send_to_peer(&target_id, peer_addr, msg).await;\n"
            "        } else {\n"
            "            self.send_to_tcp_sync(msg, addr).await?;\n"
            "        }"
        ),
        "tcp_punch_route_ws",
    )

    content = _replace_once(
        content,
        r"let \(msg, to_addr\) = self\.handle_punch_hole_request\(addr, ph, key, false\)\.await\?;\s*\n"
        r"\s*self\.tx\.send\(Data::Msg\(\s*\n"
        r"\s*msg\.into\(\),\s*\n"
        r"\s*match to_addr \{\s*\n"
        r"\s*Some\(addr\) => addr,\s*\n"
        r"\s*None => addr,\s*\n"
        r"\s*\},\s*\n"
        r"\s*\)\)\?;",
        (
            "let target_id = ph.id.clone();\n"
            "        let (msg, to_addr) = self.handle_punch_hole_request(addr, ph, key, false).await?;\n"
            "        if let Some(peer_addr) = to_addr {\n"
            "            self.send_to_peer(&target_id, peer_addr, msg).await;\n"
            "        } else {\n"
            "            self.tx.send(Data::Msg(msg.into(), addr))?;\n"
            "        }"
        ),
        "udp_punch_route_ws",
    )

    # 7) Preservar porta original com X-Real-IP / X-Forwarded-For (evita colisão em NAT corporativo)
    content = _replace_once(
        content,
        r'if let Some\(ip\) = real_ip \{\s*\n'
        r'\s*if ip\.contains\(\'\.\'\) \{\s*\n'
        r'\s*addr = format!\("\{ip\}:0"\)\.parse\(\)\.unwrap_or\(addr\);\s*\n'
        r'\s*\} else \{\s*\n'
        r'\s*addr = format!\("\[\{ip\}\]:0"\)\.parse\(\)\.unwrap_or\(addr\);\s*\n'
        r'\s*\}\s*\n'
        r'\s*\}',
        (
            f"{MARKER}\n"
            "                if let Some(raw_ip) = real_ip {\n"
            "                    let ip = raw_ip.split(',').next().unwrap_or(raw_ip).trim();\n"
            "                    let port = addr.port();\n"
            "                    if let Ok(parsed_ip) = ip.parse::<IpAddr>() {\n"
            "                        addr = SocketAddr::new(parsed_ip, port);\n"
            "                    }\n"
            "                }"
        ),
        "ws_real_ip_keep_port",
    )

    # 8) Loop persistente WSS para RegisterPk + heartbeat
    content = _replace_once(
        content,
        r"let \(a, mut b\) = ws_stream\.split\(\);\s*\n"
        r"\s*sink = Some\(Sink::Ws\(a\)\);\s*\n"
        r"\s*while let Ok\(Some\(Ok\(msg\)\)\) = timeout\(30_000, b\.next\(\)\)\.await \{\s*\n"
        r"\s*if let tungstenite::Message::Binary\(bytes\) = msg \{\s*\n"
        r"\s*if !self\.handle_tcp\(&bytes, &mut sink, addr, key, ws\)\.await \{\s*\n"
        r"\s*break;\s*\n"
        r"\s*\}\s*\n"
        r"\s*\}\s*\n"
        r"\s*\}",
        (
            "let (mut ws_sink, mut b) = ws_stream.split();\n"
            "            let mut registered_peer: Option<(String, LockPeer, u64)> = None;\n"
            "            let mut pending_ws_sink = Some(ws_sink);\n"
            "            while let Ok(Some(Ok(msg))) = timeout(30_000, b.next()).await {\n"
            "                if let tungstenite::Message::Binary(bytes) = msg {\n"
            "                    if let Ok(msg_in) = RendezvousMessage::parse_from_bytes(&bytes) {\n"
            "                        if let Some(rendezvous_message::Union::RegisterPk(rk)) = msg_in.union {\n"
            "                            let (resp, reg_info) = self.handle_ws_register_pk(rk, addr).await;\n"
            "                            if let Some(mut s) = pending_ws_sink.take() {\n"
            "                                if let Ok(out) = resp.write_to_bytes() {\n"
            "                                    if s.send(tungstenite::Message::Binary(out)).await.is_err() {\n"
            "                                        return Ok(());\n"
            "                                    }\n"
            "                                }\n"
            "                                if let Some((peer_id, peer)) = reg_info {\n"
            "                                    let conn_id = WS_CONN_SEQ.fetch_add(1, Ordering::Relaxed);\n"
            "                                    registered_peer = Some((peer_id, peer, conn_id));\n"
            "                                    pending_ws_sink = Some(s);\n"
            "                                    break;\n"
            "                                }\n"
            "                                return Ok(());\n"
            "                            }\n"
            "                        }\n"
            "                    }\n"
            "                    let mut temp_sink = pending_ws_sink.take().map(Sink::Ws);\n"
            "                    let keep_open = self.handle_tcp(&bytes, &mut temp_sink, addr, key, ws).await;\n"
            "                    pending_ws_sink = match temp_sink {\n"
            "                        Some(Sink::Ws(s)) => Some(s),\n"
            "                        _ => None,\n"
            "                    };\n"
            "                    if !keep_open {\n"
            "                        break;\n"
            "                    }\n"
            "                }\n"
            "            }\n"
            "            if let (Some((peer_id, peer, conn_id)), Some(mut ws_sink)) = (registered_peer, pending_ws_sink.take()) {\n"
            "                let (ws_tx, mut ws_rx) = mpsc::unbounded_channel::<Bytes>();\n"
            "                self.ws_peers.lock().await.insert(peer_id.clone(), (conn_id, ws_tx));\n"
            "                let mut hb_timer = interval(Duration::from_secs(WS_HEARTBEAT_SEC));\n"
            "                hb_timer.tick().await;\n"
            "                let mut last_activity = Instant::now();\n"
            "                loop {\n"
            "                    tokio::select! {\n"
            "                        _ = hb_timer.tick() => {\n"
            "                            if last_activity.elapsed().as_secs() > WS_IDLE_TIMEOUT_SEC {\n"
            "                                log::debug!(\"ws peer {} idle timeout\", peer_id);\n"
            "                                break;\n"
            "                            }\n"
            "                            if ws_sink.send(tungstenite::Message::Binary(Vec::new())).await.is_err() {\n"
            "                                break;\n"
            "                            }\n"
            "                        }\n"
            "                        Some(out_bytes) = ws_rx.recv() => {\n"
            "                            if ws_sink.send(tungstenite::Message::Binary(out_bytes.to_vec())).await.is_err() {\n"
            "                                break;\n"
            "                            }\n"
            "                        }\n"
            "                        res = b.next() => {\n"
            "                            match res {\n"
            "                                Some(Ok(tungstenite::Message::Binary(bytes))) => {\n"
            "                                    last_activity = Instant::now();\n"
            "                                    peer.write().await.last_reg_time = Instant::now();\n"
            "                                    if bytes.is_empty() {\n"
            "                                        continue;\n"
            "                                    }\n"
            "                                    if let Ok(msg_in) = RendezvousMessage::parse_from_bytes(&bytes) {\n"
            "                                        match msg_in.union {\n"
            "                                            Some(rendezvous_message::Union::RegisterPk(rk)) => {\n"
            "                                                let (resp, _) = self.handle_ws_register_pk(rk, addr).await;\n"
            "                                                if let Ok(out) = resp.write_to_bytes() {\n"
            "                                                    if ws_sink.send(tungstenite::Message::Binary(out)).await.is_err() {\n"
            "                                                        break;\n"
            "                                                    }\n"
            "                                                }\n"
            "                                            }\n"
            "                                            Some(rendezvous_message::Union::RegisterPeer(_)) => {\n"
            "                                                let mut resp = RendezvousMessage::new();\n"
            "                                                resp.set_register_peer_response(RegisterPeerResponse {\n"
            "                                                    request_pk: false,\n"
            "                                                    ..Default::default()\n"
            "                                                });\n"
            "                                                if let Ok(out) = resp.write_to_bytes() {\n"
            "                                                    if ws_sink.send(tungstenite::Message::Binary(out)).await.is_err() {\n"
            "                                                        break;\n"
            "                                                    }\n"
            "                                                }\n"
            "                                            }\n"
            "                                            _ => {}\n"
            "                                        }\n"
            "                                    }\n"
            "                                }\n"
            "                                Some(Ok(tungstenite::Message::Ping(p))) => {\n"
            "                                    last_activity = Instant::now();\n"
            "                                    peer.write().await.last_reg_time = Instant::now();\n"
            "                                    if ws_sink.send(tungstenite::Message::Pong(p)).await.is_err() {\n"
            "                                        break;\n"
            "                                    }\n"
            "                                }\n"
            "                                Some(Ok(tungstenite::Message::Pong(_))) => {\n"
            "                                    last_activity = Instant::now();\n"
            "                                    peer.write().await.last_reg_time = Instant::now();\n"
            "                                }\n"
            "                                _ => break,\n"
            "                            }\n"
            "                        }\n"
            "                    }\n"
            "                }\n"
            "                {\n"
            "                    let mut ws_map = self.ws_peers.lock().await;\n"
            "                    if ws_map.get(&peer_id).map(|(c, _)| *c) == Some(conn_id) {\n"
            "                        ws_map.remove(&peer_id);\n"
            "                    }\n"
            "                }\n"
            "                log::debug!(\"ws peer {} disconnected ({})\", peer_id, addr);\n"
            "                return Ok(());\n"
            "            }\n"
            "            sink = pending_ws_sink.map(Sink::Ws);"
        ),
        "ws_persistent_loop",
    )

    # Note: remove unused `mut` warning on ws_sink binding just before loop
    content = content.replace("let (mut ws_sink, mut b) = ws_stream.split();", "let (ws_sink, mut b) = ws_stream.split();", 1)

    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch WSS completo para hbbs 1.1.16")
    parser.add_argument("--server-dir", type=Path, required=True)
    args = parser.parse_args()
    target = args.server_dir / "src/rendezvous_server.rs"
    if not target.is_file():
        print(f"ERRO: arquivo não encontrado: {target}", file=sys.stderr)
        return 1
    changed = patch_rendezvous_server(target)
    print(f"Patch hbbs-wss {'aplicado' if changed else 'já aplicado (idempotente)'}: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
