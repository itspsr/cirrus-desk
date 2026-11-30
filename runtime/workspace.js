import RFB from "/core/rfb.js";

const form = document.querySelector("#connect-form");
const code = document.querySelector("#access-code");
const screen = document.querySelector("#screen");
const status = document.querySelector("#session-status");
const disconnect = document.querySelector("#disconnect");
const fullscreen = document.querySelector("#fullscreen");
const modifiers = { Control: 0xffe3, Alt: 0xffe9 };
const keyboard = document.querySelector("#touch-keyboard");
const keyboardToggle = document.querySelector("#toggle-keyboard");
const touchText = document.querySelector("#touch-text");
const keys = { Escape: 0xff1b, Tab: 0xff09 };
let session = null;
let reconnectTimer;
let retries = 0;
let password = "";
let connected = false;

function enableKeys(enabled) {
  keyboardToggle.disabled = !enabled;
  if (!enabled) {
    keyboard.hidden = true;
    touchText.value = "";
    keyboardToggle.setAttribute("aria-expanded", "false");
  }
  document.querySelectorAll("[data-key], [data-modifier]").forEach(button => {
    button.disabled = !enabled;
    button.setAttribute("aria-pressed", "false");
  });
}

function stop(message) {
  clearTimeout(reconnectTimer);
  const previous = session;
  session = null;
  connected = false;
  password = "";
  enableKeys(false);
  enableFiles(false);
  disconnect.disabled = true;
  status.textContent = message;
  previous?.disconnect();
}

function connect() {
  const endpoint = new URL("/websockify", location.href);
  endpoint.protocol = location.protocol === "https:" ? "wss:" : "ws:";
  const current = new RFB(screen, endpoint.href, { credentials: { password } });
  session = current;
  current.scaleViewport = true;
  current.addEventListener("connect", () => {
    if (session !== current) return;
    connected = true;
    retries = 0;
    status.textContent = "Connected";
    enableKeys(true);
    enableFiles(true);
    refresh();
  });
  current.addEventListener("securityfailure", () => {
    if (session === current) stop("Access code rejected. Enter your current code.");
  });
  current.addEventListener("credentialsrequired", () => {
    if (session === current) {
      stop("Workspace requires a current access code. Enter it to continue.");
      code.focus();
    }
  });
  current.addEventListener("disconnect", () => {
    if (session !== current) return;
    session = null;
    connected = false;
    enableKeys(false);
    enableFiles(false);
    if (retries >= 5) {
      stop("Connection lost. Enter your access code to try again.");
      return;
    }
    const delay = Math.min(2 ** retries, 16);
    retries += 1;
    status.textContent = `Disconnected. Retrying in ${delay}s (${retries}/5).`;
    reconnectTimer = setTimeout(connect, delay * 1000);
  });
}

form.addEventListener("submit", event => {
  event.preventDefault();
  stop("Connecting…");
  password = code.value;
  code.value = "";
  retries = 0;
  disconnect.disabled = false;
  connect();
});
disconnect.addEventListener("click", () => stop("Disconnected. Your workspace is still running."));
fullscreen.disabled = !document.fullscreenEnabled;
fullscreen.addEventListener("click", async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await screen.closest(".viewer").requestFullscreen();
  } catch {
    status.textContent = "Fullscreen is unavailable on this device.";
  }
});

document.querySelectorAll("[data-modifier]").forEach(button => {
  button.addEventListener("click", () => {
    if (!connected) return;
    const active = button.getAttribute("aria-pressed") !== "true";
    session.sendKey(modifiers[button.dataset.modifier], null, active);
    button.setAttribute("aria-pressed", String(active));
    session.focus();
  });
});
document.querySelectorAll("[data-key]").forEach(button => {
  button.addEventListener("click", () => {
    if (!connected) return;
    session.sendKey(keys[button.dataset.key], null);
    session.focus();
  });
});

keyboardToggle.addEventListener("click", () => {
  keyboard.hidden = !keyboard.hidden;
  keyboardToggle.setAttribute("aria-expanded", String(!keyboard.hidden));
  if (!keyboard.hidden) touchText.focus();
});
keyboard.addEventListener("submit", event => {
  event.preventDefault();
  if (!connected) return;
  for (const character of touchText.value) {
    const point = character.codePointAt(0);
    const keysym = point <= 0xff ? point : 0x01000000 | point;
    session.sendKey(keysym, null);
  }
  touchText.value = "";
  touchText.focus();
});

async function request(path, options = {}) {
  const headers = { "X-Cirrus-Request": "1" };
  if (path !== "/api/status" && password) headers["X-Cirrus-Access"] = password;
  const response = await fetch(path, { ...options, cache: "no-store", headers });
  if (!response.ok) throw new Error(String(response.status));
  return response;
}

const fileStatus = document.querySelector("#file-status");
const fileList = document.querySelector("#file-list");
const upload = document.querySelector("#upload");
const drop = document.querySelector("#drop-area");
const refreshButton = document.querySelector("#refresh-files");
let uploading = false;

function enableFiles(enabled) {
  upload.disabled = !enabled || uploading;
  refreshButton.disabled = !enabled;
  if (!enabled) {
    fileList.replaceChildren();
    fileStatus.textContent = "Connect to the desktop to transfer files.";
  }
}

async function refresh() {
  try {
    const data = await (await request("/api/files")).json();
    const entries = data.files.map(({ name }) => {
      const row = document.createElement("li");
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = name;
      button.setAttribute("aria-label", `Download ${name}`);
      button.addEventListener("click", async () => {
        button.disabled = true;
        try {
          const response = await request(`/api/download?name=${encodeURIComponent(name)}`);
          const url = URL.createObjectURL(await response.blob());
          const link = document.createElement("a");
          link.href = url;
          link.download = name;
          link.click();
          setTimeout(() => URL.revokeObjectURL(url), 30000);
          fileStatus.textContent = `Downloaded ${name}.`;
        } catch (error) {
          fileStatus.textContent = `Download unavailable (${error.message}).`;
        } finally {
          button.disabled = false;
        }
      });
      row.append(button);
      return row;
    });
    if (connected) fileList.replaceChildren(...entries);
  } catch {
    fileStatus.textContent = "Could not load workspace files.";
  }
}

async function sendFiles(files) {
  if (!connected || uploading || files.length === 0) return;
  uploading = true;
  upload.disabled = true;
  const results = [];
  try {
    for (const file of files) {
      fileStatus.textContent = `Uploading ${file.name}…`;
      try {
        if (file.size > 50 * 1024 * 1024) throw new Error("413");
        await request(`/api/upload?name=${encodeURIComponent(file.name)}`, { method: "POST", body: file });
        results.push(`${file.name} uploaded.`);
      } catch (error) {
        const reasons = { 400: "Use a simple file name.", 409: "Name already exists.", 413: "Exceeds 50 MiB." };
        results.push(`${file.name}: ${reasons[error.message] ?? "Upload failed."}`);
      }
    }
    await refresh();
    fileStatus.textContent = results.join(" ");
  } finally {
    uploading = false;
    upload.disabled = !connected;
    upload.value = "";
  }
}
upload.addEventListener("change", () => sendFiles(Array.from(upload.files)));
drop.addEventListener("dragover", event => {
  event.preventDefault();
  drop.classList.add("drop-active");
});
drop.addEventListener("dragleave", () => drop.classList.remove("drop-active"));
drop.addEventListener("drop", event => {
  event.preventDefault();
  drop.classList.remove("drop-active");
  sendFiles(Array.from(event.dataTransfer.files));
});
refreshButton.addEventListener("click", refresh);

enableKeys(false);
enableFiles(false);
request("/api/status", { signal: AbortSignal.timeout(5000) })
  .then(() => { if (!session && !password) status.textContent = "Desktop ready. Enter your access code."; })
  .catch(() => { if (!session && !password) status.textContent = "Desktop status unavailable."; });
