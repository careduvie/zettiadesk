#!/usr/bin/env bash
set -euo pipefail

# Libera as portas estritas do sinalizador hbbs e fallback E2E hbbr no UFW.
ufw allow 21115/tcp comment 'ZettiaDesk hbbs NAT Test'
ufw allow 21116/tcp comment 'ZettiaDesk hbbs TCP Hole Punching'
ufw allow 21116/udp comment 'ZettiaDesk hbbs ID & UDP Hole Punching'
ufw allow 21117/tcp comment 'ZettiaDesk hbbr Relay E2E (Fallback CGNAT)'
ufw status | grep -E '21115|21116|21117'
