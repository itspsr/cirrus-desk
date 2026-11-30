FROM debian:trixie-slim

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        arc-theme build-essential ca-certificates curl dbus-daemon dbus-x11 firefox-esr \
        fonts-inter fonts-noto-core git jq less mousepad \
        nano novnc openssh-client openssl papirus-icon-theme procps \
        python3 python3-venv thunar unzip websockify x11-utils x11vnc xauth \
        xfce4 xfce4-appfinder xfce4-terminal xvfb zip \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 1000 cirrus \
    && useradd --uid 1000 --gid cirrus --create-home --shell /bin/bash cirrus \
    && install -d -m 0700 -o cirrus -g cirrus /var/lib/cirrus \
    && install -d -m 1777 /tmp/.X11-unix

COPY desktop/ /tmp/cirrus-desktop/
RUN sh /tmp/cirrus-desktop/install.sh && rm -rf /tmp/cirrus-desktop

COPY --chmod=0755 runtime/start.sh /usr/local/bin/cirrus-start
COPY --chmod=0755 runtime/healthcheck.sh /usr/local/bin/cirrus-healthcheck
COPY runtime/index.html runtime/assistants.js runtime/workspace.js runtime/workspace.css /usr/share/novnc/
COPY runtime/cirrus_origin.py runtime/cirrus_gateway.py /usr/local/lib/cirrus/

ENV HOME=/home/cirrus \
    LANG=C.UTF-8 \
    DISPLAY=:1 \
    XDG_SESSION_TYPE=x11
WORKDIR /home/cirrus
USER cirrus
EXPOSE 6080
ENTRYPOINT ["/usr/local/bin/cirrus-start"]
