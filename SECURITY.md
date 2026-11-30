# Security policy

Cirrus Desk is a self-hosted, single-workspace desktop. Run it for trusted users. The default server port binds to loopback on Docker Engine 28 or later. Remote users connect over an authenticated SSH tunnel, then enter the workspace VNC access code. The WebSocket gateway checks for a matching browser origin on the loopback host or your configured HTTPS domain, and the desktop runs as an unprivileged container user with all Linux capabilities dropped.

A WebSocket origin check protects browser connections. SSH and the VNC access code provide authentication. Keep the host and container up to date and keep Docker access limited to trusted operators.

Report suspected vulnerabilities using [GitHub private vulnerability reporting](https://github.com/itspsr/cirrus-desk/security/advisories/new) if enabled. Include affected versions, expected and observed behavior, and relevant logs with credentials removed. For a general question without sensitive technical details, use a GitHub issue.

The optional HTTPS gateway authenticates requests before forwarding them. Browser transfers require the current desktop access code and are scoped to the dedicated Cirrus Transfers directory, limited to 50 MiB per file, and reject symlinks and overwrites.
