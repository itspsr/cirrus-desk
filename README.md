# Cirrus Desk

[Project overview](https://itspsr.github.io/work/cirrus-desk.html)

![Cirrus Desk v0.2 Workspace Anywhere release artwork](docs/assets/workspace-anywhere.webp)

Cirrus Desk is an open-source, self-hosted Linux desktop for the browser, built on Debian, XFCE, and noVNC. Use the XFCE dock to open real Linux apps, run commands on your server, and keep your projects in a persistent workspace.

[**Setup guide**](docs/setup.md) · [Remote access](docs/setup.md#remote-setup-over-ssh) · [Troubleshooting](docs/setup.md#troubleshoot-a-connection) · [Security](SECURITY.md) · [MIT License](LICENSE)

## v0.2 Workspace Anywhere

Use an [authenticated HTTPS link](docs/setup.md#optional-private-https-link) with your own domain, or connect over SSH. The new browser workspace reconnects after brief network drops, transfers files, and adds touch keyboard and modifier controls. The workspace assistant builds SSH commands, checks connectivity, and guides backups.

## See the workflow

![Animated walkthrough showing the Open desktop button, the noVNC password prompt, and the Linux terminal running pwd.](docs/assets/demo.gif)

*Illustrated walkthrough of the classic noVNC client.*

## What you get

| Feature | Included |
| --- | --- |
| Desktop | XFCE top bar, centered dock, and an original wallpaper and theme |
| Apps | Firefox, Thunar, Mousepad, XFCE Terminal, application finder, and settings |
| Developer tools | Git, Python, build tools, and a regular Linux shell |
| Storage | Persistent home directory at `/home/cirrus` |
| Access | noVNC in the browser, with SSH forwarding for remote hosts |
| Browser assistants | Setup instructions, a noVNC reachability check, and an access-security checklist |

## Quick start

On a Linux host with Docker Engine 28+ and Compose v2, run:

```sh
git clone https://github.com/itspsr/cirrus-desk.git
cd cirrus-desk
docker compose up --build --detach --wait --wait-timeout 90
docker compose exec -T desktop cat /var/lib/cirrus/vnc-code
```

If your browser is on the same computer, open [http://127.0.0.1:6080](http://127.0.0.1:6080). Enter the displayed access code and select **Connect**. For a remote server, follow the [SSH tunnel setup](docs/setup.md#remote-setup-over-ssh) first.

![How a local browser reaches Cirrus Desk through SSH and the host loopback port.](docs/assets/connection.svg)

Each Compose deployment provides one desktop session and one persistent home. Use separate deployments for separate workspaces.

## Verify a build

Run `bash tests/smoke.sh` on a Docker host. The test creates an isolated project, checks desktop startup and the browser WebSocket, and verifies home and access-code persistence across container replacement.

## License

Cirrus Desk source is available under the [MIT License](LICENSE). Bundled Debian packages retain their respective licenses. The [project logo](docs/assets/logo.svg) is available as a vector asset.
