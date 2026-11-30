"""Serve the desktop and a bounded, same-origin file drop."""

import contextlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import socket
import stat
from urllib.parse import parse_qs, urlsplit

from websockify.websocketproxy import ProxyRequestHandler, WebSocketProxy

from cirrus_origin import BrowserOrigin, browser_origin_allowed


ACCESS_FILE = Path("/var/lib/cirrus/vnc-code")
TRANSFER_DIR = Path.home() / "Cirrus Transfers"
MAX_BYTES = 50 * 1024 * 1024
MAX_LIST = 200
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,127}", re.ASCII)
CHUNK_BYTES = 65536


@contextlib.contextmanager
def transfer_directory():
    TRANSFER_DIR.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(TRANSFER_DIR, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        yield fd
    finally:
        os.close(fd)


class CirrusHandler(ProxyRequestHandler):
    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        super().end_headers()

    def do_GET(self):
        if not self.path.startswith("/api/"):
            return super().do_GET()
        route = urlsplit(self.path)
        if not self.api_allowed(require_code=route.path != "/api/status"):
            return
        if route.path == "/api/status":
            try:
                with socket.create_connection(("127.0.0.1", 5900), timeout=2):
                    pass
            except OSError:
                return self.send_error(503, "Desktop is starting")
            return self.send_json({"desktop": "ready"})
        try:
            with transfer_directory() as directory:
                if route.path == "/api/files":
                    return self.list_files(directory)
                if route.path == "/api/download":
                    return self.download(directory, self.request_name(route))
        except FileNotFoundError:
            return self.send_error(404, "File not found")
        except OSError:
            return self.send_error(409, "Transfer directory or file unavailable")
        return self.send_error(404)

    def do_POST(self):
        route = urlsplit(self.path)
        if route.path != "/api/upload":
            return self.send_error(404)
        if not self.api_allowed(write=True, require_code=True):
            return
        name = self.request_name(route)
        if not name:
            return self.send_error(400, "Use a simple file name up to 128 characters")
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,9}", lengths[0]) or "Transfer-Encoding" in self.headers:
            return self.send_error(411, "A file size is required")
        length = int(lengths[0])
        if length > MAX_BYTES:
            return self.send_error(413, "File exceeds 50 MiB")
        self.connection.settimeout(30)
        try:
            with transfer_directory() as directory:
                self.save_upload(directory, name, length)
        except FileExistsError:
            return self.send_error(409, "A file with that name already exists")
        except (TimeoutError, EOFError):
            return self.send_error(408, "Upload did not complete")
        except OSError:
            return self.send_error(500, "Could not save file")
        return self.send_json({"name": name}, status=201)

    def api_allowed(self, *, write=False, require_code=False):
        valid = self.headers.get_all("X-Cirrus-Request", []) == ["1"]
        if write:
            valid = valid and browser_origin_allowed(self.headers)
        if not valid:
            self.send_error(403, "A same-origin workspace request is required")
            return False
        if not require_code:
            return True
        supplied = self.headers.get_all("X-Cirrus-Access", [])
        try:
            expected = ACCESS_FILE.read_bytes().strip()
        except OSError:
            self.send_error(503, "Access code unavailable")
            return False
        if len(supplied) != 1 or not hmac.compare_digest(supplied[0].encode(), expected):
            self.send_error(403, "A current workspace access code is required")
            return False
        return True

    @staticmethod
    def request_name(route):
        names = parse_qs(route.query).get("name", [])
        if len(names) == 1 and SAFE_NAME.fullmatch(names[0]):
            return names[0]
        return None

    def list_files(self, directory):
        files = []
        with os.scandir(directory) as entries:
            for item in entries:
                if SAFE_NAME.fullmatch(item.name) and item.is_file(follow_symlinks=False):
                    files.append({"name": item.name})
                    if len(files) == MAX_LIST:
                        break
        return self.send_json({"files": sorted(files, key=lambda item: item["name"].lower())})

    def download(self, directory, name):
        if not name:
            return self.send_error(400, "Invalid file name")
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as source:
            details = os.fstat(source.fileno())
            if not stat.S_ISREG(details.st_mode) or details.st_size > MAX_BYTES:
                return self.send_error(409, "File is unavailable or exceeds 50 MiB")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
            self.send_header("Content-Length", str(details.st_size))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            remaining = details.st_size
            while remaining:
                block = source.read(min(CHUNK_BYTES, remaining))
                if not block:
                    break
                self.wfile.write(block)
                remaining -= len(block)

    def save_upload(self, directory, name, length):
        temporary = ".upload-" + secrets.token_hex(16)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as destination:
                remaining = length
                while remaining:
                    block = self.rfile.read(min(CHUNK_BYTES, remaining))
                    if not block:
                        raise EOFError
                    destination.write(block)
                    remaining -= len(block)
            os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
        finally:
            os.unlink(temporary, dir_fd=directory)

    def send_json(self, data, *, status=200):
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    WebSocketProxy(
        CirrusHandler,
        listen_host="0.0.0.0",
        listen_port=6080,
        target_host="127.0.0.1",
        target_port=5900,
        web="/usr/share/novnc",
        file_only=True,
        auth_plugin=BrowserOrigin(),
    ).start_server()
