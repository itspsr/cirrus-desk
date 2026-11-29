# Cirrus Desk

Cirrus Desk is a self-hosted Linux desktop you can open in your browser. It runs Debian and XFCE in a container, with a top bar, a centered dock, and an original desktop theme. Open a terminal, browse folders, edit files, or work on Git and Python projects. Terminal commands and desktop apps run on the server.

## Start your workspace

Use a Linux server with SSH access, [Docker Engine 28 or later](https://docs.docker.com/engine/network/port-publishing/), and Docker Compose v2. On the server, open the project directory and run:

```sh
docker compose up -d --build
docker compose exec -T desktop cat /var/lib/cirrus/vnc-code
```

From the computer running your browser, open an SSH tunnel and leave it running. Replace the example username and hostname with your SSH login.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:6080:127.0.0.1:6080 you@your-server
```

Open [http://127.0.0.1:6080](http://127.0.0.1:6080) in your browser. Click **Open desktop** and enter the VNC code from the first step. When Docker is on the same computer as your browser, skip the SSH tunnel.

## Work in Cirrus Desk

- Open **Files** to manage the workspace and **Terminal** to run Linux commands.
- Store projects under `/home/cirrus`. Docker preserves that directory in a named volume when the container is recreated.
- Transfer files to your server over SSH. To import a folder named `project` from the current directory, run `tar -cf - project | docker compose exec -T desktop tar -xf - -C /home/cirrus`. To export it, run `docker compose exec -T desktop tar -cf - -C /home/cirrus project > project.tar`.
- Add system packages to the Dockerfile and rebuild. For Python projects, create a virtual environment under your home directory with `python3 -m venv .venv`.

## Deployment model

One Compose deployment provides one desktop session and one persistent home directory. Deploy separate instances for separate workspaces. The desktop runs as an unprivileged user. The browser port binds to the host's loopback address and SSH authenticates and encrypts remote access. Keep port 6080 private and use your SSH account to control access. The VNC code provides an additional prompt inside the tunnel.

The server supplies CPU, memory, disk space, and network access. USB passthrough, GPU acceleration, audio streaming, and multi-tenant account management are outside this version's scope.

## Operate the service

| Task | Command |
|---|---|
| See container status | `docker compose ps` |
| Follow logs | `docker compose logs -f desktop` |
| Stop the workspace | `docker compose down` |
| Rebuild from the current base image | `docker compose build --pull && docker compose up -d` |
| Change desktop resolution | `CIRRUS_GEOMETRY=1920x1080 docker compose up -d` |

Back up important files before changing the volume configuration. `docker compose down -v` deletes the Compose volumes, including the desktop's home directory and access code.

## Verify a build

Run `bash tests/smoke.sh` on a machine with Docker Engine and Compose. The smoke test creates an isolated project, checks the HTTP and VNC endpoints, and verifies persistence across container recreation.

## License

Cirrus Desk source is available under the MIT License. Bundled Debian packages retain their respective licenses.
