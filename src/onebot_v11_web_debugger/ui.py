"""Embedded browser UI for the debugger."""

from __future__ import annotations

import json

from .config import Config


def render_index(config: Config) -> str:
    runtime = json.dumps(
        {
            "injectPath": config.inject_path,
            "uploadPath": config.upload_path,
            "resourcePath": config.resource_path,
            "browserWsPath": config.browser_ws_path,
            "publicBaseUrl": config.public_base_url.rstrip("/") if config.public_base_url else "",
            "defaults": {
                "selfId": config.self_id,
                "userId": config.default_user_id,
                "groupId": config.default_group_id,
            },
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OneBot v11 Web Debugger</title>
  <style>
    :root {{
      color-scheme: dark;
      --sidebar-width: 390px;
      --console-height: 260px;
      --bg: #101418;
      --panel: #171d23;
      --panel-2: #202832;
      --field: #0c1117;
      --border: #3a4552;
      --text: #f4f7fb;
      --muted: #9ca9b8;
      --accent: #38d39f;
      --accent-strong: #22b986;
      --danger: #ff6b6b;
      --warn: #f6c45f;
      --mono: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
      --sans: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      height: 100dvh;
      overflow: hidden;
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      line-height: 1.5;
    }}
    button, input, select, textarea {{ font: inherit; }}
    button:focus-visible, input:focus-visible, select:focus-visible,
    textarea:focus-visible, summary:focus-visible {{
      outline: 3px solid rgba(56, 211, 159, .4);
      outline-offset: 2px;
    }}
    .app {{
      height: 100dvh;
      min-height: 0;
      display: grid;
      grid-template-rows: auto minmax(0, 1fr) auto;
      overflow: hidden;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      gap: 18px;
      align-items: center;
      padding: 16px 22px;
      border-bottom: 1px solid var(--border);
      background: #11171d;
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    h1 {{ margin: 0; font-size: 20px; line-height: 1.2; letter-spacing: 0; }}
    .subtitle {{ margin: 5px 0 0; color: var(--muted); font-size: 13px; }}
    .status-pill {{
      min-width: 134px;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 7px 12px;
      color: var(--warn);
      font-size: 13px;
      text-align: center;
      white-space: nowrap;
    }}
    .status-pill.connected {{ color: var(--accent); }}
    main {{
      display: grid;
      grid-template-columns: var(--sidebar-width) 8px minmax(0, 1fr);
      min-height: 0;
      overflow: hidden;
    }}
    aside {{
      border-right: 1px solid var(--border);
      background: var(--panel);
      padding: 18px;
      overflow: auto;
      min-width: 0;
    }}
    .splitter {{
      background: #0b1015;
      border-right: 1px solid var(--border);
      cursor: col-resize;
      touch-action: none;
    }}
    .splitter:hover, .splitter.dragging {{ background: rgba(56, 211, 159, .22); }}
    .chat {{ min-width: 0; padding: 18px; overflow: auto; }}
    .messages {{
      display: grid;
      gap: 12px;
      align-content: start;
      grid-auto-rows: max-content;
    }}
    .panel, .group {{ display: grid; gap: 10px; }}
    .panel {{ gap: 14px; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    label {{ color: var(--muted); font-size: 13px; font-weight: 700; }}
    input, select, textarea {{
      width: 100%;
      min-height: 42px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--field);
      color: var(--text);
      padding: 10px 12px;
    }}
    textarea {{ min-height: 128px; resize: vertical; font-family: var(--mono); }}
    .button-row {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    button {{
      min-height: 42px;
      border: 1px solid transparent;
      border-radius: 8px;
      color: #05291d;
      background: var(--accent);
      padding: 9px 14px;
      font-weight: 800;
      cursor: pointer;
    }}
    button:hover {{ background: var(--accent-strong); }}
    button.secondary {{ background: transparent; border-color: var(--border); color: var(--text); }}
    button.secondary:hover {{ border-color: var(--accent); }}
    button.compact {{ min-height: 36px; padding: 7px 10px; }}
    button:disabled {{ cursor: not-allowed; opacity: .55; }}
    .status {{ min-height: 22px; color: var(--muted); font-size: 13px; }}
    .status.error {{ color: var(--danger); }}
    .message {{
      display: grid;
      gap: 6px;
      max-width: min(720px, 86%);
      height: max-content;
      min-width: 0;
    }}
    .message.user {{ justify-self: end; }}
    .message.bot {{ justify-self: start; }}
    .message-meta {{
      color: var(--muted);
      font-size: 12px;
      font-family: var(--mono);
    }}
    .message.user .message-meta {{ text-align: right; }}
    .bubble {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 11px 13px;
      background: var(--panel);
      overflow-wrap: anywhere;
      min-width: 0;
    }}
    .message.user .bubble {{
      background: #123227;
      border-color: rgba(56, 211, 159, .45);
    }}
    .message.bot .bubble {{ background: var(--panel-2); }}
    .console-shell {{
      border-top: 1px solid var(--border);
      background: #0d1217;
      min-height: 46px;
      max-height: min(60vh, 520px);
      overflow: hidden;
    }}
    .console-resizer {{
      display: none;
      height: 8px;
      cursor: row-resize;
      background: #0b1015;
      border-bottom: 1px solid var(--border);
      touch-action: none;
    }}
    .console-resizer:hover, .console-resizer.dragging {{
      background: rgba(56, 211, 159, .22);
    }}
    .console-shell:not(.collapsed) .console-resizer {{ display: block; }}
    .console-head {{
      min-height: 46px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 7px 14px;
    }}
    .console-title {{
      display: flex;
      gap: 8px;
      align-items: center;
      color: var(--muted);
      font-size: 13px;
      font-weight: 800;
    }}
    .console-count {{
      min-width: 26px;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 2px 7px;
      color: var(--text);
      text-align: center;
      font-family: var(--mono);
      font-size: 12px;
    }}
    .console-actions {{ display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }}
    .console-body {{
      height: calc(var(--console-height) - 54px);
      min-height: 74px;
      overflow: auto;
      padding: 0 14px 14px;
      display: grid;
      gap: 8px;
      align-content: start;
      grid-auto-rows: max-content;
    }}
    .console-shell.collapsed .console-body {{ display: none; }}
    .console-item {{
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--field);
      overflow: hidden;
      min-width: 0;
    }}
    .console-item.warn {{ border-color: rgba(246, 196, 95, .7); }}
    .console-item.error {{ border-color: rgba(255, 107, 107, .75); }}
    .console-item-head {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 8px 10px;
      background: rgba(32, 40, 50, .75);
      font-size: 12px;
      font-family: var(--mono);
      color: var(--muted);
    }}
    .console-message {{
      padding: 9px 10px;
      overflow-wrap: anywhere;
      white-space: pre-wrap;
      line-height: 1.45;
    }}
    .event {{
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--panel);
      margin: 0 0 12px;
      overflow: hidden;
    }}
    .event-head {{
      display: flex;
      justify-content: space-between;
      gap: 12px;
      padding: 11px 13px;
      border-bottom: 1px solid var(--border);
      background: var(--panel-2);
    }}
    .event-title {{ font-weight: 800; overflow-wrap: anywhere; }}
    .event-meta {{
      color: var(--muted);
      font-size: 12px;
      font-family: var(--mono);
      text-align: right;
    }}
    .event-body {{ padding: 13px; display: grid; gap: 10px; }}
    .segments {{
      display: grid;
      gap: 8px;
      align-content: start;
      grid-auto-rows: max-content;
    }}
    .segment {{
      border: 1px solid rgba(78, 92, 108, .9);
      border-radius: 8px;
      padding: 10px 12px;
      background: var(--field);
      overflow-wrap: anywhere;
      white-space: pre-wrap;
      line-height: 1.45;
      min-width: 0;
    }}
    .segment-type {{
      color: var(--muted);
      font-family: var(--mono);
      font-size: 12px;
      margin-bottom: 4px;
    }}
    .segment img {{
      display: block;
      max-width: min(420px, 100%);
      max-height: 280px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: #05080c;
      cursor: zoom-in;
    }}
    .image-preview {{
      position: fixed;
      inset: 0;
      z-index: 100;
      display: none;
      place-items: center;
      padding: 24px;
      background: rgba(5, 8, 12, .88);
    }}
    .image-preview.open {{ display: grid; }}
    .image-preview img {{
      max-width: min(96vw, 1400px);
      max-height: 88vh;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #05080c;
      object-fit: contain;
    }}
    .image-preview button {{
      position: absolute;
      top: 16px;
      right: 16px;
    }}
    details {{ border-top: 1px solid var(--border); padding-top: 9px; }}
    summary {{ cursor: pointer; color: var(--muted); min-height: 30px; }}
    pre {{
      margin: 8px 0 0;
      overflow: auto;
      max-height: 320px;
      padding: 12px;
      border-radius: 8px;
      background: #06090d;
      color: #d9f2ff;
      font-family: var(--mono);
      font-size: 12px;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }}
    .empty {{
      border: 1px dashed var(--border);
      border-radius: 8px;
      color: var(--muted);
      padding: 24px;
      text-align: center;
      white-space: pre-wrap;
    }}
    @media (max-width: 860px) {{
      header {{ align-items: flex-start; flex-direction: column; }}
      .app {{ overflow: auto; }}
      body {{ overflow: auto; }}
      main {{ grid-template-columns: 1fr; overflow: visible; }}
      .splitter {{ display: none; }}
      aside {{ border-right: 0; border-bottom: 1px solid var(--border); }}
      .chat {{ min-height: 45vh; }}
      .grid-2 {{ grid-template-columns: 1fr; }}
      .message {{ max-width: 100%; }}
      .console-body {{ height: min(220px, calc(var(--console-height) - 54px)); }}
    }}
  </style>
</head>
<body>
  <div class="app">
    <header>
      <div>
        <h1>OneBot v11 Web Debugger</h1>
        <p class="subtitle">Reverse WebSocket simulator for NoneBot message debugging.</p>
      </div>
      <div id="connection" class="status-pill">Connecting</div>
    </header>
    <main>
      <aside>
        <form class="panel" id="composer">
          <div class="grid-2">
            <div class="group">
              <label for="message-type">Context</label>
              <select id="message-type" name="message_type">
                <option value="private">Private</option>
                <option value="group">Group</option>
              </select>
            </div>
            <div class="group">
              <label for="self-id">Self ID</label>
              <input id="self-id" name="self_id" autocomplete="off">
            </div>
          </div>
          <div class="grid-2">
            <div class="group">
              <label for="user-id">User ID</label>
              <input id="user-id" name="user_id" autocomplete="off">
            </div>
            <div class="group" id="group-field">
              <label for="group-id">Group ID</label>
              <input id="group-id" name="group_id" autocomplete="off">
            </div>
          </div>
          <div class="group">
            <label for="text">Text command or message</label>
            <textarea id="text" name="text" placeholder="/help"></textarea>
          </div>
          <div class="group">
            <label for="image-url">Image URL</label>
            <input id="image-url" name="image_url" type="url" placeholder="https://example.com/image.png">
          </div>
          <div class="group">
            <label for="image-file">Image upload</label>
            <input id="image-file" name="image_file" type="file" accept="image/*">
            <button type="button" class="secondary compact" id="clear-image">Clear image</button>
          </div>
          <div class="button-row">
            <button type="submit" id="send">Send event</button>
            <button type="button" class="secondary" id="clear-chat">Clear chat</button>
          </div>
          <div class="status" id="status" role="status" aria-live="polite">Connecting...</div>
        </form>
      </aside>
      <div id="main-splitter" class="splitter" role="separator" aria-orientation="vertical"></div>
      <section class="chat" aria-label="Chat messages">
        <div id="messages" class="messages">
          <div class="empty">No messages yet. Send a message to start debugging.</div>
        </div>
      </section>
    </main>
    <section id="console-shell" class="console-shell collapsed" aria-label="Protocol console">
      <div
        id="console-resizer"
        class="console-resizer"
        role="separator"
        aria-orientation="horizontal"
      ></div>
      <div class="console-head">
        <div class="console-title">
          <span>Console</span>
          <span id="console-count" class="console-count">0</span>
        </div>
        <div class="console-actions">
          <button type="button" class="secondary compact" id="toggle-console">Open</button>
          <button type="button" class="secondary compact" id="clear-console">Clear</button>
        </div>
      </div>
      <div id="console-body" class="console-body"></div>
    </section>
    <div id="image-preview" class="image-preview" aria-hidden="true">
      <button type="button" class="secondary compact" id="image-preview-close">Close</button>
      <img id="image-preview-image" alt="">
    </div>
  </div>
  <script>window.__WEB_DEBUG__ = {runtime};</script>
  <script>
    const config = window.__WEB_DEBUG__;
    const form = document.querySelector("#composer");
    const statusEl = document.querySelector("#status");
    const connEl = document.querySelector("#connection");
    const messagesEl = document.querySelector("#messages");
    const consoleShell = document.querySelector("#console-shell");
    const consoleBody = document.querySelector("#console-body");
    const consoleCount = document.querySelector("#console-count");
    const mainSplitter = document.querySelector("#main-splitter");
    const consoleResizer = document.querySelector("#console-resizer");
    const typeEl = document.querySelector("#message-type");
    const groupField = document.querySelector("#group-field");
    const sendButton = document.querySelector("#send");
    const clearChatButton = document.querySelector("#clear-chat");
    const clearConsoleButton = document.querySelector("#clear-console");
    const toggleConsoleButton = document.querySelector("#toggle-console");
    const clearImageButton = document.querySelector("#clear-image");
    const imagePreview = document.querySelector("#image-preview");
    const imagePreviewImage = document.querySelector("#image-preview-image");
    const imagePreviewClose = document.querySelector("#image-preview-close");
    const state = {{
      chatEvents: [],
      consoleEvents: [],
      onebotConnected: false,
      consoleOpen: false
    }};

    document.querySelector("#self-id").value = config.defaults.selfId;
    document.querySelector("#user-id").value = config.defaults.userId;
    document.querySelector("#group-id").value = config.defaults.groupId;

    restorePanelSizes();
    typeEl.addEventListener("change", updateContextVisibility);
    clearChatButton.addEventListener("click", () => {{ state.chatEvents = []; renderChat(); }});
    clearConsoleButton.addEventListener("click", () => {{
      state.consoleEvents = [];
      renderConsole();
    }});
    toggleConsoleButton.addEventListener("click", toggleConsole);
    clearImageButton.addEventListener("click", clearImageInput);
    imagePreviewClose.addEventListener("click", closeImagePreview);
    imagePreview.addEventListener("click", (event) => {{
      if (event.target === imagePreview) closeImagePreview();
    }});
    document.addEventListener("keydown", (event) => {{
      if (event.key === "Escape") closeImagePreview();
    }});
    bindResize(mainSplitter, {{
      axis: "x",
      onMove: (event) => resizeSidebar(event.clientX)
    }});
    bindResize(consoleResizer, {{
      axis: "y",
      onMove: (event) => resizeConsole(window.innerHeight - event.clientY)
    }});
    form.addEventListener("submit", async (event) => {{
      event.preventDefault();
      await submitEvent();
    }});
    updateContextVisibility();
    connectBrowserSocket();

    function updateContextVisibility() {{
      groupField.style.display = typeEl.value === "group" ? "grid" : "none";
    }}

    function setStatus(message, isError = false) {{
      statusEl.textContent = message;
      statusEl.classList.toggle("error", isError);
    }}

    function setConnection(status) {{
      state.onebotConnected = status === "connected";
      connEl.textContent = state.onebotConnected ? "OneBot connected" : "OneBot disconnected";
      connEl.classList.toggle("connected", state.onebotConnected);
      sendButton.disabled = !state.onebotConnected;
    }}

    function clearImageInput() {{
      document.querySelector("#image-url").value = "";
      document.querySelector("#image-file").value = "";
      setStatus("Image input cleared");
    }}

    function toggleConsole() {{
      state.consoleOpen = !state.consoleOpen;
      renderConsole();
    }}

    function restorePanelSizes() {{
      const sidebarWidth = Number(localStorage.getItem("debugger.sidebarWidth"));
      if (Number.isFinite(sidebarWidth)) setSidebarWidth(sidebarWidth);
      const consoleHeight = Number(localStorage.getItem("debugger.consoleHeight"));
      if (Number.isFinite(consoleHeight)) setConsoleHeight(consoleHeight);
    }}

    function setSidebarWidth(width) {{
      const next = clamp(width, 280, Math.min(560, window.innerWidth - 360));
      document.documentElement.style.setProperty("--sidebar-width", `${{next}}px`);
      localStorage.setItem("debugger.sidebarWidth", String(Math.round(next)));
    }}

    function setConsoleHeight(height) {{
      const next = clamp(height, 120, Math.min(window.innerHeight * 0.5, 520));
      document.documentElement.style.setProperty("--console-height", `${{next}}px`);
      localStorage.setItem("debugger.consoleHeight", String(Math.round(next)));
    }}

    function resizeSidebar(clientX) {{
      if (window.innerWidth <= 860) return;
      setSidebarWidth(clientX);
    }}

    function resizeConsole(height) {{
      if (window.innerWidth <= 860 || !state.consoleOpen) return;
      setConsoleHeight(height);
    }}

    function bindResize(handle, options) {{
      let dragging = false;
      handle.addEventListener("pointerdown", (event) => {{
        dragging = true;
        handle.classList.add("dragging");
        handle.setPointerCapture(event.pointerId);
        event.preventDefault();
      }});
      handle.addEventListener("pointermove", (event) => {{
        if (!dragging) return;
        options.onMove(event);
      }});
      handle.addEventListener("pointerup", (event) => {{
        dragging = false;
        handle.classList.remove("dragging");
        handle.releasePointerCapture(event.pointerId);
      }});
      handle.addEventListener("pointercancel", () => {{
        dragging = false;
        handle.classList.remove("dragging");
      }});
    }}

    function clamp(value, min, max) {{
      return Math.max(min, Math.min(max, value));
    }}

    async function submitEvent() {{
      sendButton.disabled = true;
      setStatus("Sending...");
      try {{
        const image = await resolveImage();
        const payload = {{
          message_type: typeEl.value,
          self_id: document.querySelector("#self-id").value.trim(),
          user_id: document.querySelector("#user-id").value.trim(),
          group_id: document.querySelector("#group-id").value.trim(),
          text: document.querySelector("#text").value,
          image
        }};
        const response = await fetch(config.injectPath, {{
          method: "POST",
          headers: {{ "content-type": "application/json" }},
          body: JSON.stringify(payload)
        }});
        const data = await response.json();
        if (!response.ok || !data.ok) throw new Error(data.error || "Injection failed");
        setStatus("Event sent");
      }} catch (error) {{
        setStatus(error.message || String(error), true);
      }} finally {{
        sendButton.disabled = !state.onebotConnected;
        document.querySelector("#image-file").value = "";
      }}
    }}

    async function resolveImage() {{
      const url = document.querySelector("#image-url").value.trim();
      if (url) return {{ file: url, url }};
      const file = document.querySelector("#image-file").files[0];
      if (!file) return null;
      const data = await readFileAsDataURL(file);
      const response = await fetch(config.uploadPath, {{
        method: "POST",
        headers: {{ "content-type": "application/json" }},
        body: JSON.stringify({{ filename: file.name, mime: file.type, data }})
      }});
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.error || "Upload failed");
      return result.image;
    }}

    function readFileAsDataURL(file) {{
      return new Promise((resolve, reject) => {{
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(file);
      }});
    }}

    function connectBrowserSocket() {{
      const scheme = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${{scheme}}://${{location.host}}${{config.browserWsPath}}`);
      ws.addEventListener("open", () => setStatus("Browser channel connected"));
      ws.addEventListener("message", (event) => {{
        const payload = JSON.parse(event.data);
        if (payload.type === "ready") {{
          setConnection(payload.onebotConnected ? "connected" : "disconnected");
          return;
        }}
        if (payload.type === "pong") return;
        if (payload.type === "status") {{
          setConnection(payload.status);
          setStatus(payload.error || payload.status, payload.status !== "connected");
        }}
        routeEvent(payload);
      }});
      ws.addEventListener("close", () => {{
        setConnection("disconnected");
        setStatus("Browser channel disconnected. Retrying...", true);
        setTimeout(connectBrowserSocket, 1200);
      }});
      ws.addEventListener("error", () => setStatus("Browser WebSocket error", true));
    }}

    function routeEvent(payload) {{
      if (isChatEvent(payload)) {{
        state.chatEvents.push(payload);
        renderChat();
        return;
      }}
      state.consoleEvents.unshift(payload);
      renderConsole();
    }}

    function isChatEvent(event) {{
      if (event.type === "event" && Array.isArray(event.message)) return true;
      return event.type === "action" && event.supported === true && Array.isArray(event.message);
    }}

    function renderChat() {{
      if (!state.chatEvents.length) {{
        messagesEl.replaceChildren(
          emptyNode("No messages yet. Send a message to start debugging.")
        );
        return;
      }}
      messagesEl.replaceChildren(...state.chatEvents.map(renderChatMessage));
      messagesEl.parentElement.scrollTop = messagesEl.parentElement.scrollHeight;
    }}

    function renderChatMessage(event) {{
      const root = document.createElement("article");
      const role = event.type === "event" ? "user" : "bot";
      root.className = `message ${{role}}`;
      const meta = document.createElement("div");
      meta.className = "message-meta";
      meta.textContent = chatMeta(event, role);
      const bubble = document.createElement("div");
      bubble.className = "bubble";
      const segments = document.createElement("div");
      segments.className = "segments";
      for (const segment of eventSegments(event)) {{
        segments.append(renderSegment(segment));
      }}
      if (!segments.children.length) {{
        segments.append(emptyNode(eventSummary(event)));
      }}
      bubble.append(segments);
      root.append(meta, bubble);
      return root;
    }}

    function chatMeta(event, role) {{
      if (role === "user") {{
        const raw = event.raw || {{}};
        const context = raw.message_type === "group"
          ? `group ${{raw.group_id ?? ""}}`
          : "private";
        return `you · ${{context}} · #${{event.message_id || raw.message_id || ""}}`;
      }}
      return `bot · ${{event.action || "send_msg"}} · #${{event.message_id || ""}}`;
    }}

    function renderConsole() {{
      consoleShell.classList.toggle("collapsed", !state.consoleOpen);
      toggleConsoleButton.textContent = state.consoleOpen ? "Close" : "Open";
      consoleCount.textContent = String(state.consoleEvents.length);
      if (!state.consoleEvents.length) {{
        consoleBody.replaceChildren(emptyNode("No console events."));
        return;
      }}
      consoleBody.replaceChildren(...state.consoleEvents.map(renderConsoleItem));
    }}

    function renderConsoleItem(event) {{
      const root = document.createElement("article");
      root.className = `console-item ${{consoleSeverity(event)}}`;
      const head = document.createElement("div");
      head.className = "console-item-head";
      const title = document.createElement("span");
      title.textContent = eventTitle(event);
      const meta = document.createElement("span");
      meta.textContent = eventMeta(event);
      head.append(title, meta);
      const message = document.createElement("div");
      message.className = "console-message";
      message.textContent = displayText(eventSummary(event));
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Raw JSON";
      const pre = document.createElement("pre");
      pre.textContent = JSON.stringify(event.raw || event, null, 2);
      details.append(summary, pre);
      root.append(head, message, details);
      return root;
    }}

    function consoleSeverity(event) {{
      if (event.type === "error" || event.raw?.status === "failed") return "error";
      if (event.supported === false || event.status === "disconnected") return "warn";
      return "info";
    }}

    function renderEvent(event) {{
      const root = document.createElement("article");
      root.className = "event";
      const head = document.createElement("div");
      head.className = "event-head";
      const title = document.createElement("div");
      title.className = "event-title";
      title.textContent = eventTitle(event);
      const meta = document.createElement("div");
      meta.className = "event-meta";
      meta.textContent = eventMeta(event);
      head.append(title, meta);
      const body = document.createElement("div");
      body.className = "event-body";
      const segments = document.createElement("div");
      segments.className = "segments";
      for (const segment of eventSegments(event)) {{
        segments.append(renderSegment(segment));
      }}
      if (!segments.children.length) {{
        const empty = document.createElement("div");
        empty.className = "segment";
        empty.textContent = displayText(eventSummary(event));
        segments.append(empty);
      }}
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Raw JSON";
      const pre = document.createElement("pre");
      pre.textContent = JSON.stringify(event.raw || event, null, 2);
      details.append(summary, pre);
      body.append(segments, details);
      root.append(head, body);
      return root;
    }}

    function emptyNode(text) {{
      const node = document.createElement("div");
      node.className = "empty";
      node.textContent = displayText(text);
      return node;
    }}

    function displayText(value) {{
      return String(value ?? "")
        .replace(/\\r\\n/g, "\\n")
        .replace(/\\r/g, "\\n")
        .replace(/\\\\n/g, "\\n");
    }}

    function eventTitle(event) {{
      if (event.type === "event") return "simulated event";
      if (event.type === "action") {{
        return event.supported === false
          ? `unsupported action: ${{event.action}}`
          : `bot action: ${{event.action}}`;
      }}
      if (event.raw?.status === "failed") return "failed response";
      if (event.raw?.status === "ok") return "action response";
      if (event.type === "packet") return `${{event.direction || ""}} packet`.trim();
      if (event.type === "status") return `connection: ${{event.status}}`;
      return event.type || "event";
    }}

    function eventMeta(event) {{
      if (event.raw?.status) {{
        const retcode = event.raw.retcode ?? "";
        return `${{event.raw.status}} ${{retcode}}`.trim();
      }}
      return event.message_id || event.action || event.status || "";
    }}

    function eventSegments(event) {{
      if (Array.isArray(event.message)) return event.message;
      if (Array.isArray(event.raw?.message)) return event.raw.message;
      return [];
    }}

    function eventSummary(event) {{
      if (typeof event.message === "string") return event.message;
      if (event.error) return event.error;
      if (typeof event.raw?.message === "string") return event.raw.message;
      if (typeof event.raw?.wording === "string") return event.raw.wording;
      if (event.raw?.status) {{
        const retcode = event.raw.retcode ?? "unknown";
        return `${{event.raw.status}} response, retcode ${{retcode}}`;
      }}
      if (event.status) return event.status;
      return "No renderable segments";
    }}

    function renderSegment(segment) {{
      const root = document.createElement("div");
      root.className = "segment";
      const normalized = segment && typeof segment === "object"
        ? segment
        : {{ type: "raw", data: {{ value: segment }} }};
      const type = document.createElement("div");
      type.className = "segment-type";
      type.textContent = normalized.type || "raw";
      root.append(type);
      const data = normalized.data || {{}};
      if (normalized.type === "text") {{
        root.append(document.createTextNode(displayText(data.text || "")));
      }} else if (normalized.type === "image") {{
        const image = document.createElement("img");
        image.src = imageSource(data);
        image.alt = data.filename || "Image segment";
        image.addEventListener("click", () => openImagePreview(image.src, image.alt));
        root.append(image);
      }} else if (normalized.type === "at") {{
        root.append(document.createTextNode(`@${{data.qq || data.user_id || data.id || ""}}`));
      }} else {{
        const pre = document.createElement("pre");
        pre.textContent = JSON.stringify(data, null, 2);
        root.append(pre);
      }}
      return root;
    }}

    function imageSource(data) {{
      const source = data.preview_url || data.url || data.file || "";
      if (typeof source === "string" && source.startsWith("base64://")) {{
        const mime = data.mime || "image/png";
        return `data:${{mime}};base64,${{source.slice("base64://".length)}}`;
      }}
      if (typeof source === "string" && config.publicBaseUrl) {{
        const publicResource = `${{config.publicBaseUrl}}${{config.resourcePath}}`;
        if (source.startsWith(publicResource)) {{
          return `${{config.resourcePath}}${{source.slice(publicResource.length)}}`;
        }}
      }}
      return source;
    }}

    function openImagePreview(src, alt) {{
      if (!src) return;
      imagePreviewImage.src = src;
      imagePreviewImage.alt = alt || "Image preview";
      imagePreview.classList.add("open");
      imagePreview.setAttribute("aria-hidden", "false");
    }}

    function closeImagePreview() {{
      imagePreview.classList.remove("open");
      imagePreview.setAttribute("aria-hidden", "true");
      imagePreviewImage.removeAttribute("src");
    }}
  </script>
</body>
</html>"""
