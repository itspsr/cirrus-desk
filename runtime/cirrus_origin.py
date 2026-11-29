"""Require a same-origin browser connection to the SSH-forwarded desktop."""

import re

from websockify.auth_plugins import AuthenticationError, BasePlugin


LOOPBACK_HOST = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::([0-9]{1,5}))?", re.ASCII | re.IGNORECASE)


class LoopbackOrigin(BasePlugin):
    def authenticate(self, headers, target_host, target_port):
        hosts = headers.get_all("Host", [])
        origins = headers.get_all("Origin", [])
        if len(hosts) == 1 and len(origins) == 1:
            host = hosts[0].lower()
            match = LOOPBACK_HOST.fullmatch(host)
            if match and (match[1] is None or 1 <= int(match[1]) <= 65535):
                if origins[0] == f"http://{host}":
                    return
        raise AuthenticationError(response_msg="Cirrus Desk requires a same-origin loopback connection.")
