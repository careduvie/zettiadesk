# [Zettiadesk-HBBS-WSS] Fork AGPL-3.0 do rustdesk-server 1.1.16 com suporte completo a WSS (RegisterPk + heartbeat)
FROM docker.io/library/rust:1.83-bookworm AS builder

RUN apt-get update -y && apt-get install -y --no-install-recommends \
    ca-certificates \
    cmake \
    g++ \
    gcc \
    git \
    libsqlite3-dev \
    libssl-dev \
    pkg-config \
    python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 --branch 1.1.16 --recurse-submodules https://github.com/rustdesk/rustdesk-server.git .

COPY apply_hbbs_wss.py /tmp/apply_hbbs_wss.py
RUN python3 /tmp/apply_hbbs_wss.py --server-dir /src

RUN cargo build --release --bin hbbs

FROM docker.io/library/debian:bookworm-slim
RUN apt-get update -y && apt-get install -y --no-install-recommends \
    ca-certificates \
    libsqlite3-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /src/target/release/hbbs /usr/bin/hbbs
WORKDIR /root
EXPOSE 21115 21116 21116/udp 21118
CMD ["hbbs", "-k", "_"]
