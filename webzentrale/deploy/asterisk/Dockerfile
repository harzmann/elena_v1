FROM debian:bookworm-slim AS build
ARG ASTERISK_VERSION=22.12.0
RUN apt-get update && apt-get install -y --no-install-recommends build-essential ca-certificates curl pkg-config libedit-dev libjansson-dev libsqlite3-dev uuid-dev libxml2-dev libssl-dev libncurses-dev libsrtp2-dev libcurl4-openssl-dev libopus-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /build
RUN curl -fsSLO https://downloads.asterisk.org/pub/telephony/asterisk/releases/asterisk-${ASTERISK_VERSION}.tar.gz && curl -fsSLO https://downloads.asterisk.org/pub/telephony/asterisk/releases/asterisk-${ASTERISK_VERSION}.sha256 && sha256sum -c asterisk-${ASTERISK_VERSION}.sha256 && tar xzf asterisk-${ASTERISK_VERSION}.tar.gz
WORKDIR /build/asterisk-${ASTERISK_VERSION}
RUN ./configure --with-pjproject-bundled --with-jansson-bundled && make menuselect.makeopts && menuselect/menuselect --disable BUILD_NATIVE menuselect.makeopts && make -j2 && make install DESTDIR=/rootfs
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libedit2 libjansson4 libsqlite3-0 libuuid1 libxml2 libssl3 libncurses6 libsrtp2-1 libcurl4 libopus0 && rm -rf /var/lib/apt/lists/* && useradd --uid 10002 --gid 0 --no-create-home asterisk
COPY --from=build /rootfs/usr/ /usr/
COPY --from=build /rootfs/var/lib/asterisk/ /var/lib/asterisk/
COPY --from=build /rootfs/etc/asterisk/ /etc/asterisk/
RUN mkdir -p /var/run/asterisk /var/log/asterisk /var/spool/asterisk /var/lib/asterisk/keys /var/cache/asterisk && chown -R 10002:0 /var/run/asterisk /var/log/asterisk /var/spool/asterisk /var/lib/asterisk /var/cache/asterisk
USER 10002:0
CMD ["asterisk", "-f", "-g"]
