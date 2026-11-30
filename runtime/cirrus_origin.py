"""Origin policy for the Cirrus Desk gateway."""

import os
import re

from websockify.auth_plugins import AuthenticationError, BasePlugin


LOOPBACK = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::([0-9]{1,5}))?", re.ASCII)
DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}", re.ASCII)


def browser_origin_allowed(headers):
    hosts = headers.get_all("Host", [])
    origins = headers.get_all("Origin", [])
    if len(hosts) != 1 or len(origins) != 1:
        return False
    host = hosts[0].lower()
    match = LOOPBACK.fullmatch(host)
    if match and (match[1] is None or 1 <= int(match[1]) <= 65535):
        return origins[0] == f"http://{host}"
    domain = os.getenv("CIRRUS_DOMAIN", "").lower()
    return bool(DOMAIN.fullmatch(domain) and host == domain and origins[0] == f"https://{domain}")


class BrowserOrigin(BasePlugin):
    def authenticate(self, headers, target_host, target_port):
        if not browser_origin_allowed(headers):
            raise AuthenticationError(response_msg="Cirrus Desk requires an approved same-origin connection.")
