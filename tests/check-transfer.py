"""Exercise the browser transfer routes through an isolated Compose service."""

from http.client import HTTPConnection
import json
import sys


def request(port, method, route, status, body=None, **headers):
    with HTTPConnectionContext("127.0.0.1", port, timeout=10) as connection:
        connection.request(method, route, body, headers)
        response = connection.getresponse()
        assert response.status == status, (method, route, response.status, response.read())
        return response.read()


class HTTPConnectionContext(HTTPConnection):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


if __name__ == "__main__":
    port = int(sys.argv[1])
    browser = {"X-Cirrus-Request": "1"}
    authenticated = {**browser, "X-Cirrus-Access": sys.stdin.readline().strip()}
    origin = f"http://127.0.0.1:{port}"
    upload = "/api/upload?name=smoke.txt"
    content = b"cirrus transfer"

    request(port, "GET", "/api/files", 403)
    request(port, "GET", "/api/status", 200, **browser)
    request(port, "GET", "/api/files", 403, **browser)
    request(port, "POST", upload, 403, content, Origin="https://untrusted.example", **authenticated)
    request(port, "POST", "/api/upload?name=..%2Foutside", 400, content, Origin=origin, **authenticated)
    listing = json.loads(request(port, "GET", "/api/files", 200, **authenticated))
    if not any(file["name"] == "smoke.txt" for file in listing["files"]):
        request(port, "POST", upload, 201, content, Origin=origin, **authenticated)
    request(port, "POST", upload, 409, b"overwrite", Origin=origin, **authenticated)
    received = request(port, "GET", "/api/download?name=smoke.txt", 200, **authenticated)
    assert received == content
    print("File transfer, cross-origin rejection and overwrite protection passed.")
