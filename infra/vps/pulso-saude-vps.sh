#!/usr/bin/env bash
# Coletor leve de saúde do VPS local do ZettiaDesk (cron */5 * * * *).
# Zero-Leak: lê PULSO_URL, PULSO_TOKEN e SERVIDOR_NOME de ~/.config/zettiadesk-pulso.env (chmod 600).
set -euo pipefail
export LC_ALL=C

ENV_FILE="${ZETTIA_PULSO_ENV:-$HOME/.config/zettiadesk-pulso.env}"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Arquivo de configuração ausente: $ENV_FILE" >&2
  exit 1
fi

# shellcheck disable=SC1090
source "$ENV_FILE"

: "${PULSO_URL:?Defina PULSO_URL em $ENV_FILE}"
: "${PULSO_TOKEN:?Defina PULSO_TOKEN em $ENV_FILE}"
SERVIDOR_NOME="${SERVIDOR_NOME:-vps-local}"
HBBS_DB="${HBBS_DB:-$HOME/zettiadesk-hbbs/data/db_v2.sqlite3}"

# Amostra real de CPU (1 segundo entre duas leituras de /proc/stat)
read -r _ u1 n1 s1 i1 w1 q1 sq1 st1 _ < /proc/stat
t1=$((u1 + n1 + s1 + i1 + w1 + q1 + sq1 + st1))
id1=$((i1 + w1))
sleep 1
read -r _ u2 n2 s2 i2 w2 q2 sq2 st2 _ < /proc/stat
t2=$((u2 + n2 + s2 + i2 + w2 + q2 + sq2 + st2))
id2=$((i2 + w2))
dt=$((t2 - t1))
did=$((id2 - id1))
if (( dt > 0 )); then
  CPU_PCT="$(awk -v dt="$dt" -v did="$did" 'BEGIN { printf "%.1f", ((dt - did) * 100.0) / dt }')"
else
  CPU_PCT="0.0"
fi

# Memória RAM (%)
RAM_PCT="$(awk '
  /^MemTotal:/ { total=$2 }
  /^MemAvailable:/ { avail=$2 }
  END { if (total > 0) printf "%.1f", ((total - avail) * 100.0) / total; else print "0.0" }
' /proc/meminfo)"

# Disco raiz (%)
DISCO_PCT="$(df -P / | awk 'NR==2 { gsub(/%/, "", $5); printf "%.1f", $5 }')"

# Load average 1m e uptime (segundos)
LOAD_1M="$(awk '{ print $1 }' /proc/loadavg)"
UPTIME_SEG="$(awk '{ printf "%d", $1 }' /proc/uptime)"

# Quantidade de peers cadastrados no db_v2.sqlite3 do hbbs (leitura somente leitura)
PEERS_HBBS="0"
if [[ -f "$HBBS_DB" ]] && command -v python3 >/dev/null 2>&1; then
  PEERS_HBBS="$(python3 -c '
import sqlite3, sys
try:
    con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True, timeout=3)
    row = con.execute("SELECT COUNT(*) FROM peer").fetchone()
    print(int(row[0]) if row else 0)
except Exception:
    print(0)
' "$HBBS_DB" 2>/dev/null || echo 0)"
fi

# Status dos serviços críticos
HBBS_ATIVO="false"
HBBR_ATIVO="false"
CADDY_ATIVO="false"
if command -v podman >/dev/null 2>&1; then
  if podman ps --format '{{.Names}}' 2>/dev/null | grep -qx 'zettiadesk-hbbs'; then
    HBBS_ATIVO="true"
  fi
  if podman ps --format '{{.Names}}' 2>/dev/null | grep -qx 'zettiadesk-hbbr'; then
    HBBR_ATIVO="true"
  fi
fi
if command -v systemctl >/dev/null 2>&1; then
  if systemctl is-active --quiet caddy 2>/dev/null; then
    CADDY_ATIVO="true"
  fi
fi

PAYLOAD="$(cat <<EOF
{"servidor":"${SERVIDOR_NOME}","cpu_pct":${CPU_PCT},"ram_pct":${RAM_PCT},"disco_pct":${DISCO_PCT},"load_1m":${LOAD_1M},"peers_hbbs":${PEERS_HBBS},"sessoes_relay":0,"uptime_segundos":${UPTIME_SEG},"hbbs_ativo":${HBBS_ATIVO},"hbbr_ativo":${HBBR_ATIVO},"caddy_ativo":${CADDY_ATIVO}}
EOF
)"

curl -fsS --max-time 10 \
  -X POST "$PULSO_URL" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${PULSO_TOKEN}" \
  -d "$PAYLOAD" >/dev/null
