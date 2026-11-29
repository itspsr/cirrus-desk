#!/bin/sh
set -eu

curl --noproxy '*' --fail --silent --show-error --max-time 2 \
    http://127.0.0.1:6080/vnc.html >/dev/null
pgrep --euid cirrus --exact xfce4-session >/dev/null
pgrep --euid cirrus --exact xfwm4 >/dev/null
python3 - <<'PY'
from socket import create_connection

with create_connection(("127.0.0.1", 5900), timeout=2) as connection:
    with connection.makefile("rb") as stream:
        banner = stream.read(12)
        if not banner.startswith(b"RFB "):
            raise SystemExit("The desktop is not serving RFB.")
        connection.sendall(b"RFB 003.008\n")
        security_count = int.from_bytes(stream.read(1), "big")
        security_types = stream.read(security_count)
        if security_types != b"\x02":
            raise SystemExit("RFB must require password authentication.")
PY
