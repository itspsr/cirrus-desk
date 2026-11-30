# Set up Cirrus Desk

Cirrus Desk runs one persistent Debian/XFCE workspace per Docker Compose deployment. Work through [the local setup](#local-setup) if Docker and your browser are on the same computer. Use [the remote setup](#remote-setup-over-ssh) if Docker runs on a separate server.

## Prerequisites

- Linux host with Git, Docker Engine 28 or later, and Docker Compose v2. Your account must be able to run Docker commands.
- A modern browser on the computer you use to connect.
- For remote use, an SSH account and network access to the server's SSH port.

Check Docker and Compose on the host before continuing.

```sh
git --version
docker version
docker compose version
docker info
```

## Local setup

Clone and build the project on the Docker host.

```sh
git clone https://github.com/itspsr/cirrus-desk.git
cd cirrus-desk
docker compose up --build --detach --wait --wait-timeout 90
docker compose ps
```

The first build downloads Debian packages. The wait timeout applies to service readiness after the build. Once the desktop is healthy, retrieve its workspace access code.

```sh
docker compose exec -T desktop cat /var/lib/cirrus/vnc-code
```

Open [http://127.0.0.1:6080](http://127.0.0.1:6080), enter the access code, and select **Connect**. You can then use the dock to open the file manager, browser, terminal, editor, application finder, and settings.

## Remote setup over SSH

![Browser traffic reaches the remote desktop through an SSH tunnel and the server's loopback port.](assets/connection.svg)

1. SSH into the server. Run the clone, Compose, and access-code commands from [Local setup](#local-setup) on the server.
2. On the computer running your browser, start this command in a separate terminal. Replace `you@your-server` with your SSH login and hostname. Keep the terminal open while you work.

   ```sh
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:6080:127.0.0.1:6080 you@your-server
   ```

3. On your computer, open [http://127.0.0.1:6080](http://127.0.0.1:6080), enter the access code from the server, and select **Connect**.

SSH authenticates the remote connection and encrypts traffic between your computer and the server. Keep the published browser port bound to the host's loopback address. The workspace access code is an additional desktop prompt. Open the desktop from its loopback URL in the browser. The WebSocket gateway requires the browser origin to match that loopback address and port.

## Optional private HTTPS link

For a bookmarked URL, point a DNS name you control at the Docker host and allow inbound TCP ports 80 and 443. The bundled Caddy configuration obtains and renews HTTPS certificates and requires a browser login before serving the workspace. Use a unique, strong password for that login. The desktop asks for its separate VNC access code after you connect.

Generate the password hash interactively on the Docker host.

```sh
docker run --rm -it caddy:2.11-alpine caddy hash-password
```

Add these settings to the repository's `.env` file. Use your domain and paste the generated bcrypt hash inside single quotes.

```dotenv
CIRRUS_DOMAIN=desk.example.com
CIRRUS_PASSWORD_HASH='<paste the generated bcrypt hash here>'
```

```sh
chmod 600 .env
docker compose -f compose.yaml -f compose.https.yaml up --build -d --wait
```

Open your configured HTTPS domain. Sign in as `cirrus` with the password you hashed, then use the workspace access code from the local setup. The link identifies the workspace and requires both credentials. When maintaining this deployment, include both Compose files in each command. Use SSH-only mode on hosts where you cannot expose the two HTTPS service ports.

## Use the browser workspace

- **Reconnect** retries a dropped connection up to five times. The access code stays in the page's memory while reconnecting. Closing the tab leaves the Linux desktop running. Reopening the page requires the code again.
- **File transfer** becomes available after you connect with the workspace access code. It accepts dropped files or the file picker. Files appear under `~/Cirrus Transfers`. Select a filename to download it. Files are limited to 50 MiB and names to 128 ASCII letters, numbers, spaces, dots, underscores, and hyphens. Start each name with a letter or number. Existing files are preserved.
- **Touch controls** scale the desktop to the screen. Use the Fullscreen button where supported, tap Ctrl or Alt to hold and release a modifier, and open Touch keyboard to send text from a phone keyboard.
- **Workspace assistant** builds an SSH command, checks gateway reachability, and shows backup commands you can review and run yourself.

## Configure the port and resolution

In the repository root on the Docker host, create a file named `.env` if you want settings to persist between Compose commands.

| Variable | Default | Purpose |
| --- | --- | --- |
| `CIRRUS_PORT` | `6080` | Host loopback port. The container continues to listen on port 6080. |
| `CIRRUS_GEOMETRY` | `1600x1000` | Desktop size in pixels. Width must be 640–3840 and height 480–2160. |

Example `.env`:

```dotenv
CIRRUS_PORT=6081
CIRRUS_GEOMETRY=1920x1080
```

Apply changes with `docker compose up --detach --wait`. If you changed the server port to 6081, use `-L 127.0.0.1:6080:127.0.0.1:6081` in the SSH command. If only your computer's port 6080 is busy, leave the server as configured and use `-L 127.0.0.1:6081:127.0.0.1:6080`, then open port 6081 in your browser.

## Manage files and backups

Desktop files and settings live in `/home/cirrus`. This directory stays in a named Docker volume when a container is replaced. For a remote host, use SSH file transfer to put files on the server first, then run the import command on the server from the repository root.

```sh
# Import a directory called project into your desktop home.
tar -cf - project | docker compose exec -T desktop tar -xf - -C /home/cirrus

# Export the directory to an archive on the Docker host.
docker compose exec -T desktop tar -cf - -C /home/cirrus project > project.tar

# Back up the full desktop home. Close apps that might be writing files first.
docker compose exec -T desktop tar -cf - -C /home/cirrus . > cirrus-home.tar
```

To restore a trusted home archive into a new or empty workspace, run `docker compose exec -T desktop tar -xf - -C /home/cirrus < cirrus-home.tar`. Existing filenames can be overwritten. The separate access-code volume is outside this backup.

## Maintain the workspace

Run these commands from the repository root on the Docker host.

| Task | Command |
| --- | --- |
| View status | `docker compose ps` |
| Watch logs | `docker compose logs -f desktop` |
| Stop and remove the container while keeping the workspace | `docker compose down` |
| Update from the current Git branch | `git pull --ff-only && docker compose build --pull && docker compose up -d --wait` |
| Verify with an isolated stack | `bash tests/smoke.sh` |

For additional system packages, edit the Dockerfile and rebuild with `docker compose up -d --build --wait`. For Python work, create a virtual environment inside your project with `python3 -m venv .venv`.

To rotate the access code, remove the code file and restart the desktop. This disconnects active browser sessions.

```sh
docker compose exec -T desktop rm /var/lib/cirrus/vnc-code
docker compose restart desktop
docker compose up --detach --wait
docker compose exec -T desktop cat /var/lib/cirrus/vnc-code
```

`docker compose down -v` deletes both named volumes, including the desktop home and access code. Use it only when intentionally resetting a workspace.

## Troubleshoot a connection

On the Cirrus Desk start page, select **Run diagnostics** to check gateway and VNC listener reachability. Select **Connect** with your access code to verify the desktop session.

| Symptom | What to check |
| --- | --- |
| Docker command fails | Confirm Docker Engine is running, your account has access, and `docker compose version` succeeds. |
| Port already in use | Change the host port or the client-side SSH port as described under [Configure the port and resolution](#configure-the-port-and-resolution). |
| Browser cannot connect | Confirm the container is healthy, the SSH terminal is still running, and the browser URL uses the client-side port. |
| noVNC rejects the code | Read the current code from the same deployment and enter it again. Codes are case-sensitive. |
| Desktop fails to start | Run `docker compose ps` and `docker compose logs --tail=100 desktop`. Check the configured geometry and available disk space. |

If the stack is not healthy, start with its logs. If the stack is healthy but the remote URL is unreachable, run `curl -f http://127.0.0.1:6080/` on the server using the configured server port. A successful response narrows the issue to the SSH tunnel or client-side port.
