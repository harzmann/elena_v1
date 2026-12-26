# Copyright (c) 2026 Joerg Harzmann. Build tools only, never a target runtime.
FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    qemu-user-static proot e2fsprogs fdisk xz-utils dosfstools mtools python3 \
    ca-certificates unzip curl binutils qemu-system-arm && rm -rf /var/lib/apt/lists/*
WORKDIR /work
