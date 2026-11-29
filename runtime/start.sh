#!/usr/bin/env bash
set -euo pipefail

geometry=${CIRRUS_GEOMETRY:-1600x1000}
if [[ ! $geometry =~ ^([1-9][0-9]{2,3})x([1-9][0-9]{2,3})$ ]] ||
   (( BASH_REMATCH[1] < 640 || BASH_REMATCH[1] > 3840 ||
      BASH_REMATCH[2] < 480 || BASH_REMATCH[2] > 2160 )); then
    echo "CIRRUS_GEOMETRY must be WIDTHxHEIGHT between 640x480 and 3840x2160." >&2
    exit 1
fi

access_file=/var/lib/cirrus/vnc-code
if [[ ! -s $access_file ]]; then
    new_code=$(mktemp /var/lib/cirrus/.vnc-code.XXXXXXXX)
    openssl rand -base64 6 > "$new_code"
    mv -f "$new_code" "$access_file"
fi
mapfile -t existing_codes < "$access_file"
if [[ ${#existing_codes[@]} != 1 || ! ${existing_codes[0]} =~ ^[A-Za-z0-9+/]{8}$ ]]; then
    echo "Invalid access code file. Remove /var/lib/cirrus/vnc-code and restart to regenerate it." >&2
    exit 1
fi
unset existing_codes
chmod 600 "$access_file"

XDG_RUNTIME_DIR=$(mktemp -d /tmp/cirrus-session.XXXXXXXX)
export XDG_RUNTIME_DIR
export XAUTHORITY="$XDG_RUNTIME_DIR/Xauthority"
touch "$XAUTHORITY"
xauth -q add "$DISPLAY" . "$(openssl rand -hex 16)"

children=()
cleanup() {
    if (( ${#children[@]} )); then
        kill "${children[@]}" 2>/dev/null || true
        wait "${children[@]}" 2>/dev/null || true
    fi
    rm -rf -- "$XDG_RUNTIME_DIR"
}
trap cleanup EXIT
trap 'exit 0' INT TERM

# These paths belong to the fixed display inside this single-session container.
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
Xvfb "$DISPLAY" -screen 0 "${geometry}x24" -nolisten tcp -auth "$XAUTHORITY" &
display_pid=$!
children+=("$display_pid")

for (( attempt = 0; attempt < 80; attempt++ )); do
    if xdpyinfo >/dev/null 2>&1; then
        break
    fi
    if ! kill -0 "$display_pid" 2>/dev/null; then
        echo "The X server stopped during startup." >&2
        exit 1
    fi
    sleep 0.15
done
if ! xdpyinfo >/dev/null 2>&1; then
    echo "Timed out waiting for the X server." >&2
    exit 1
fi

dbus-run-session -- startxfce4 &
children+=("$!")

x11vnc -display "$DISPLAY" -auth "$XAUTHORITY" -localhost -noipv6 \
    -rfbport 5900 -passwdfile "$access_file" -forever -noxdamage \
    -safer -desktop 'Cirrus Desk' &
children+=("$!")

PYTHONPATH=/usr/local/lib/cirrus websockify --web=/usr/share/novnc --file-only \
    --auth-plugin=cirrus_origin.LoopbackOrigin 0.0.0.0:6080 127.0.0.1:5900 &
children+=("$!")

exit_status=0
wait -n "${children[@]}" || exit_status=$?
echo "A desktop service exited with status $exit_status." >&2
exit 1
