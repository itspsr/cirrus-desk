"""Check that the browser WebSocket endpoint carries a live VNC session."""

import base64
import hashlib
import os
import re
import socket
import sys


def read_exact(stream, length):
    data = stream.read(length)
    if len(data) != length:
        raise RuntimeError("WebSocket closed before the expected data arrived")
    return data


def read_vnc_frame(stream):
    opcode, length = read_exact(stream, 2)
    if opcode != 0x82 or not 0 < length < 126:
        raise RuntimeError("Expected an unmasked binary frame with VNC handshake data")
    return read_exact(stream, length)


def send_vnc_frame(connection, payload):
    mask = os.urandom(4)
    masked = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
    connection.sendall(bytes([0x82, 0x80 | len(payload)]) + mask + masked)


def check_rfb(port, path, origin, expected_status):
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    accept = base64.b64encode(
        hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
    ).decode("ascii")

    with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
        connection.sendall(
            (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{port}\r\n"
                + (f"Origin: {origin}\r\n" if origin is not None else "")
                + "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\n"
                "Sec-WebSocket-Version: 13\r\n"
                "Sec-WebSocket-Protocol: binary\r\n"
                "\r\n"
            ).encode("ascii")
        )

        with connection.makefile("rb") as stream:
            status = stream.readline().decode("ascii").split()
            if len(status) < 2 or status[1] != expected_status:
                raise RuntimeError(f"Expected HTTP {expected_status}, got {' '.join(status)}")
            if expected_status != "101":
                return

            headers = {}
            for line in stream:
                if line == b"\r\n":
                    break
                name, value = line.decode("ascii").split(":", 1)
                headers[name.lower()] = value.strip()
            if headers.get("sec-websocket-accept") != accept:
                raise RuntimeError("Server returned an invalid WebSocket handshake")

            banner = read_vnc_frame(stream)
            if not re.fullmatch(rb"RFB 003\.00[78]\n", banner):
                raise RuntimeError("VNC server returned an invalid RFB banner")

            send_vnc_frame(connection, banner)
            security_types = bytearray(read_vnc_frame(stream))
            while len(security_types) < 1 + security_types[0]:
                security_types.extend(read_vnc_frame(stream))
            if 1 in security_types[1:] or 2 not in security_types[1:]:
                raise RuntimeError("VNC server must offer password authentication and disallow anonymous access")


if __name__ == "__main__":
    port = int(sys.argv[1])
    path = sys.argv[2]
    check_rfb(port, path, "https://untrusted.example", "403")
    check_rfb(port, path, None, "403")
    check_rfb(port, path, f"http://127.0.0.1:{port}", "101")
    print("Browser WebSocket reaches a VNC session that requires authentication.")
