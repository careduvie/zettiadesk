#!/usr/bin/env bash
set -euo pipefail

# Libera apenas as portas estritas do sinalizador hbbs (sem relay hbbr) no UFW.
ufw allow 21115/tcp comment 'ZettiaDesk hbbs NAT Test'
ufw allow 21116/tcp comment 'ZettiaDesk hbbs TCP Hole Punching'
ufw allow 21116/udp comment 'ZettiaDesk hbbs ID & UDP Hole Punching'
ufw status | grep -E '21115|21116'
