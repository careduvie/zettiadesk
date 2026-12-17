#!/usr/bin/env bash
set -euo pipefail

# Sobe ou recria os containers zettiadesk-hbbs e zettiadesk-hbbr em Podman rootless
# Mantem 100% dos demais containers existentes no host intactos.

DATA_DIR="${HOME}/zettiadesk-hbbs/data"
mkdir -p "${DATA_DIR}"
chmod 700 "${HOME}/zettiadesk-hbbs" "${DATA_DIR}"

podman rm -f zettiadesk-hbbs zettiadesk-hbbr 2>/dev/null || true

podman run -d \
  --name zettiadesk-hbbs \
  --restart=always \
  --network=host \
  -v "${DATA_DIR}:/root:z" \
  docker.io/rustdesk/rustdesk-server:1.1.16 \
  hbbs -k _

for _ in $(seq 1 20); do
  if [ -s "${DATA_DIR}/id_ed25519.pub" ]; then
    break
  fi
  sleep 1
done

if [ ! -s "${DATA_DIR}/id_ed25519.pub" ]; then
  echo "ERRO: id_ed25519.pub nao foi gerada pelo hbbs." >&2
  podman logs zettiadesk-hbbs || true
  exit 1
fi

podman run -d \
  --name zettiadesk-hbbr \
  --restart=always \
  --network=host \
  -v "${DATA_DIR}:/root:z" \
  docker.io/rustdesk/rustdesk-server:1.1.16 \
  hbbr -k _

chmod 600 "${DATA_DIR}/id_ed25519"
echo "Containers zettiadesk-hbbs e zettiadesk-hbbr ativos. Chave publica:"
cat "${DATA_DIR}/id_ed25519.pub"
echo ""
