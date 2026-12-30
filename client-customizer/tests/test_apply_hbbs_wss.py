"""Testes unitários e de idempotência para infra/vps/hbbs-wss/apply_hbbs_wss.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

HBBS_WSS_DIR = Path(__file__).resolve().parents[2] / "infra/vps/hbbs-wss"
if str(HBBS_WSS_DIR) not in sys.path:
    sys.path.insert(0, str(HBBS_WSS_DIR))

from apply_hbbs_wss import MARKER, PatchError, patch_rendezvous_server  # noqa: E402

SAMPLE_RS = """
use std::{
    collections::HashMap,
    net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr},
    sync::atomic::{AtomicBool, AtomicUsize, Ordering},
    sync::Arc,
    time::Instant,
};
static ALWAYS_USE_RELAY: AtomicBool = AtomicBool::new(false);
pub struct RendezvousServer {
    tcp_punch: Arc<Mutex<HashMap<SocketAddr, Sink>>>,
    pm: PeerMap,
}
impl RendezvousServer {
    pub async fn start() {
        let mut rs = Self {
            tcp_punch: Arc::new(Mutex::new(HashMap::new())),
            pm,
        };
    }
    async fn handle_tcp(&mut self) {
                    if let Some(peer) = self.pm.get_in_memory(&rf.id).await {
                        let mut msg_out = RendezvousMessage::new();
                        rf.socket_addr = AddrMangle::encode(addr).into();
                        msg_out.set_request_relay(rf);
                        let peer_addr = peer.read().await.socket_addr;
                        self.tx.send(Data::Msg(msg_out.into(), peer_addr)).ok();
                    }
    }
    async fn handle_punch_hole_request(&mut self) {
        if let Some(peer) = self.pm.get(&id).await {
            let (elapsed, peer_addr) = {
                let r = peer.read().await;
                (r.last_reg_time.elapsed().as_millis() as i64, r.socket_addr)
            };
            if elapsed >= REG_TIMEOUT {
                return Ok((msg_out, None));
            }
            if ALWAYS_USE_RELAY.load(Ordering::SeqCst) || (peer_is_lan ^ is_lan) {
                ph.nat_type = NatType::SYMMETRIC.into();
            }
            let same_intranet: bool = !ws
                && peer_is_lan;
        }
    }
    async fn handle_online_request(&mut self) {
                if elapsed < REG_TIMEOUT {
                    states[states_idx] |= 0x01 << bit_idx;
                }
    }
    #[inline]
    async fn handle_tcp_punch_hole_request(&mut self) {
        let (msg, to_addr) = self.handle_punch_hole_request(addr, ph, key, ws).await?;
        if let Some(addr) = to_addr {
            self.tx.send(Data::Msg(msg.into(), addr))?;
        } else {
            self.send_to_tcp_sync(msg, addr).await?;
        }
    }
    async fn handle_udp_punch_hole_request(&mut self) {
        let (msg, to_addr) = self.handle_punch_hole_request(addr, ph, key, false).await?;
        self.tx.send(Data::Msg(
            msg.into(),
            match to_addr {
                Some(addr) => addr,
                None => addr,
            },
        ))?;
    }
    async fn handle_listener_inner(&mut self) {
                if let Some(ip) = real_ip {
                    if ip.contains('.') {
                        addr = format!("{ip}:0").parse().unwrap_or(addr);
                    } else {
                        addr = format!("[{ip}]:0").parse().unwrap_or(addr);
                    }
                }
            let (a, mut b) = ws_stream.split();
            sink = Some(Sink::Ws(a));
            while let Ok(Some(Ok(msg))) = timeout(30_000, b.next()).await {
                if let tungstenite::Message::Binary(bytes) = msg {
                    if !self.handle_tcp(&bytes, &mut sink, addr, key, ws).await {
                        break;
                    }
                }
            }
    }
}
"""


class TestApplyHbbsWss(unittest.TestCase):
    def test_patch_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rs = Path(tmp) / "rendezvous_server.rs"
            rs.write_text(SAMPLE_RS, encoding="utf-8")
            self.assertTrue(patch_rendezvous_server(rs))
            out = rs.read_text(encoding="utf-8")
            self.assertIn(MARKER, out)
            self.assertIn("ws_peers", out)
            self.assertIn("handle_ws_register_pk", out)
            self.assertIn("send_to_peer", out)
            self.assertIn("WS_HEARTBEAT_SEC", out)
            self.assertIn("SocketAddr::new(parsed_ip, port)", out)
            self.assertNotIn(r"\1", out)
            self.assertIn("pending_ws_sink.take()", out)
            self.assertNotIn("let (mut ws_sink, mut b) = ws_stream.split();", out)
            self.assertIn("let (ws_sink, mut b) = ws_stream.split();", out)
            self.assertFalse(patch_rendezvous_server(rs))
            self.assertEqual(out, rs.read_text(encoding="utf-8"))

    def test_fails_when_anchor_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rs = Path(tmp) / "rendezvous_server.rs"
            rs.write_text("// missing anchors", encoding="utf-8")
            with self.assertRaises(PatchError):
                patch_rendezvous_server(rs)


if __name__ == "__main__":
    unittest.main()
