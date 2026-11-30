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
    origin = f"http://127.0.0.1:{port}"
    upload = "/api/upload?name=smoke.txt"
    content = b"cirrus transfer"

    request(port, "GET", "/api/files", 403)
    request(port, "GET", "/api/status", 200, **browser)
    request(port, "POST", upload, 403, content, Origin="https://untrusted.example", **browser)
    request(port, "POST", "/api/upload?name=..%2Foutside", 400, content, Origin=origin, **browser)
    listing = json.loads(request(port, "GET", "/api/files", 200, **browser))
    if not any(file["name"] == "smoke.txt" for file in listing["files"]):
        request(port, "POST", upload, 201, content, Origin=origin, **browser)
    request(port, "POST", upload, 409, b"overwrite", Origin=origin, **browser)
    received = request(port, "GET", "/api/download?name=smoke.txt", 200, **browser)
    assert received == content
    print("File transfer, cross-origin rejection and overwrite protection passed.")
