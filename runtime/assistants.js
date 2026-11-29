"use strict";

const output = document.querySelector("#assistant-output");
const connection = document.querySelector("#connection");

document.querySelector("#setup").addEventListener("click", () => {
  output.textContent = [
    "On the Docker host, run this from the Cirrus Desk folder:",
    "docker compose exec -T desktop cat /var/lib/cirrus/vnc-code",
    "",
    "Open the desktop and enter the access code when prompted.",
    "For remote access, keep the SSH tunnel running while you work.",
  ].join("\n");
});

document.querySelector("#security").addEventListener("click", () => {
  output.textContent = [
    "Keep the browser port bound to loopback.",
    "Use an authenticated SSH tunnel from another machine.",
    "Keep the VNC access code private and rebuild after security updates.",
    "Use one trusted user or team per deployment.",
  ].join("\n");
});

connection.addEventListener("click", async () => {
  connection.disabled = true;
  output.textContent = "Checking the browser client…";
  try {
    const response = await fetch("/vnc.html", {
      method: "HEAD",
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    output.textContent = response.ok
      ? "The noVNC page is reachable. Select Open desktop to connect and authenticate."
      : `The noVNC page returned HTTP ${response.status}. Check docker compose logs desktop.`;
  } catch {
    output.textContent = "Could not reach the noVNC page. Check your SSH tunnel and the service status.";
  } finally {
    connection.disabled = false;
  }
});
