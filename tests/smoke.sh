#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  echo "Smoke test requires Docker Engine and the Docker Compose plugin." >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Smoke test cannot reach the Docker Engine." >&2
  exit 1
fi

project="cirrus-smoke-$$"
CIRRUS_PORT=$(python3 - <<'PY'
import socket

with socket.socket() as listener:
    listener.bind(("127.0.0.1", 0))
    print(listener.getsockname()[1])
PY
)
export CIRRUS_PORT
compose=(docker compose --project-name "$project")

cleanup() {
  status=$?
  if (( status != 0 )); then
    "${compose[@]}" ps || true
    "${compose[@]}" logs --no-color --tail=100 || true
  fi
  "${compose[@]}" down --volumes || true
}
trap cleanup EXIT

check_desktop() {
  local root="http://127.0.0.1:$CIRRUS_PORT"
  local homepage client attempt

  test "$("${compose[@]}" port desktop 6080)" = "127.0.0.1:$CIRRUS_PORT"
  homepage=$(curl --noproxy '*' --fail --silent --show-error --max-time 10 "$root/")
  test -n "$homepage"
  [[ "$homepage" == *vnc.html* ]]
  [[ "$homepage" == *workspace.js* ]]
  "${compose[@]}" exec -T desktop cat /var/lib/cirrus/vnc-code | python3 tests/check-transfer.py "$CIRRUS_PORT"
  client=$(curl --noproxy '*' --fail --silent --show-error --max-time 10 "$root/vnc.html")
  [[ "$client" == *noVNC* ]]
  python3 tests/check-rfb.py "$CIRRUS_PORT" /websockify
  "${compose[@]}" exec -T desktop sh -eu -c '
    test "$(id -u)" = 1000
    test "$(id -g)" = 1000
    test "$HOME" = /home/cirrus
    test -w "$HOME"
    test "$(stat -c %a /var/lib/cirrus/vnc-code)" = 600
  '
  for (( attempt = 0; attempt < 15; attempt++ )); do
    if "${compose[@]}" exec -T desktop sh -c '
      pgrep --euid cirrus --exact xfwm4 >/dev/null &&
      pgrep --euid cirrus --exact xfce4-panel >/dev/null
    '; then
      return
    fi
    sleep 1
  done
  echo "The XFCE window manager and panel did not both start." >&2
  return 1
}

"${compose[@]}" up --build --detach --wait --wait-timeout 90
check_desktop
"${compose[@]}" exec -T desktop sh -eu -c   'printf "%s\n" "$1" > "$HOME/.cirrus-smoke-marker"' sh "$project"

# A forced replacement exercises persistence across different containers.
old_container=$("${compose[@]}" ps -q desktop)
old_access=$("${compose[@]}" exec -T desktop sha256sum /var/lib/cirrus/vnc-code)
"${compose[@]}" up --detach --force-recreate --wait --wait-timeout 90
new_container=$("${compose[@]}" ps -q desktop)
test "$old_container" != "$new_container"
"${compose[@]}" exec -T desktop cmp "/home/cirrus/Cirrus Transfers/smoke.txt" - < <(printf "cirrus transfer")
check_desktop
test "$("${compose[@]}" exec -T desktop sh -eu -c 'cat "$HOME/.cirrus-smoke-marker"')" = "$project"
test "$("${compose[@]}" exec -T desktop sha256sum /var/lib/cirrus/vnc-code)" = "$old_access"
echo "Desktop routes, VNC authentication, runtime identity and volume persistence passed."
