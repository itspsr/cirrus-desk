"use strict";

const output = document.querySelector("#assistant-output");
const connection = document.querySelector("#connection");

document.querySelector("#setup").addEventListener("click", () => {
  const host = document.querySelector("#ssh-host").value.trim();
  const port = Number(document.querySelector("#ssh-port").value);
  if (!/^[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$/.test(host) ||
      !Number.isInteger(port) || port < 1 || port > 65535) {
    output.textContent = "Enter an SSH destination such as you@server.example and a port from 1 to 65535.";
    return;
  }
  output.textContent = [
    "Run this on the device using the browser:",
    `ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:6080:127.0.0.1:${port} ${host}`,
    "Keep the tunnel open and visit http://127.0.0.1:6080.",
  ].join("\n");
});

document.querySelector("#security").addEventListener("click", () => {
  output.textContent = [
    "Close apps writing to your workspace. On the Docker host, run:",
    "docker compose exec -T desktop tar -cf - -C /home/cirrus . > cirrus-home.tar",
    "Check the archive with tar -tf cirrus-home.tar and store it somewhere private.",
  ].join("\n");
});

connection.addEventListener("click", async () => {
  connection.disabled = true;
  output.textContent = "Checking the desktop gateway…";
  try {
    const response = await fetch("/api/status", {
      cache: "no-store",
      redirect: "error",
      headers: { "X-Cirrus-Request": "1" },
      signal: AbortSignal.timeout(5000),
    });
    output.textContent = response.ok
      ? "Gateway and desktop listener are reachable. Connect with your workspace access code."
      : `Gateway returned HTTP ${response.status}. Check docker compose ps and docker compose logs desktop.`;
  } catch {
    output.textContent = "Gateway unreachable. Check the SSH tunnel or HTTPS connection and try again.";
  } finally {
    connection.disabled = false;
  }
});
