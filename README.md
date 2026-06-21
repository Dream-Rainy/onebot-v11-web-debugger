# OneBot v11 Web Debugger

[中文文档](README_CN.md)

`onebot-v11-web-debugger` is a standalone browser-based debugger for the
OneBot v11 reverse WebSocket protocol. It connects to a running NoneBot
application through `nonebot-adapter-onebot.v11`, lets you simulate private and
group messages from a Web UI, and renders bot replies and protocol packets in a
local timeline.

This project is **not** a NoneBot adapter. Your NoneBot app should still use the
real OneBot v11 adapter. That keeps plugins using SAA, uniseg, or direct
`nonebot.adapters.onebot.v11` types on their normal compatibility path.

## Status

The project has an initial OneBot v11 adaptation for the message-debugging path.
It is suitable for testing common text/image message flows and simple plugin
responses, but it is not a full OneBot v11 platform implementation.

Current protocol support:

| Area | Status |
| --- | --- |
| Reverse WebSocket connection | Supported |
| `X-Self-ID` handshake header | Supported |
| `X-Client-Role: Universal` handshake header | Supported |
| `Authorization: Bearer <token>` | Supported |
| Minimal `meta_event.lifecycle.connect` | Supported |
| Private message events | Supported |
| Group message events | Supported |
| Array-format message segments | Supported |
| Text message input | Supported |
| Image URL input | Supported |
| Browser image upload | Supported |
| Uploaded image HTTP resources | Supported |
| `send_msg` | Supported |
| `send_private_msg` | Supported |
| `send_group_msg` | Supported |
| `get_login_info` | Supported |
| `get_friend_list` | Supported |
| Unsupported action visibility | Supported |
| Heartbeat events | Not implemented |
| Notice/request event simulation | Not implemented |
| Full friend/group/member state | Not implemented |
| Full OneBot v11 API coverage | Not implemented |

## Features

- Local Web UI for composing message events and inspecting replies.
- Persistent reverse WebSocket connection to a NoneBot OneBot v11 endpoint.
- Connection status and reconnect visibility in the browser.
- Private/group context selection with configurable `self_id`, `user_id`, and
  `group_id`.
- Text, image URL, and local image upload inputs.
- Uploaded images served through debugger HTTP URLs that can be made reachable
  from the NoneBot process.
- Chat-style rendering for simulated user messages and bot send actions.
- Protocol console for raw packets, action requests, action responses, errors,
  and unsupported actions.
- Session-local positive 32-bit integer `message_id` generation.

## Installation

From a local checkout:

```bash
uv venv
uv pip install -e .
```

For development dependencies:

```bash
uv pip install -e ".[dev]"
```

If you are not using `uv`, any standard Python packaging tool that supports
PEP 517 projects can install the package:

```bash
python -m pip install -e .
```

Python 3.10 or newer is required.

## Quick Start

1. Start your NoneBot application with `nonebot-adapter-onebot.v11` enabled and a
   reverse WebSocket endpoint available.

2. Start the debugger and point it at that endpoint:

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000
```

3. Open the debugger UI:

```text
http://127.0.0.1:8088/
```

4. Send a private or group message from the browser. NoneBot receives it through
   the real OneBot v11 adapter, and supported bot send actions are rendered back
   in the UI.

If your OneBot v11 adapter requires an access token:

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000 \
  --access-token your-token
```

## CLI Options

| Option | Default | Description |
| --- | --- | --- |
| `--connect` | Required | OneBot v11 reverse WebSocket URL. |
| `--host` | `127.0.0.1` | Host for the debugger Web server. |
| `--port` | `8088` | Port for the debugger Web server. |
| `--self-id` | `debug-bot` | Bot ID used in the handshake and generated events. |
| `--access-token` | None | Optional OneBot access token. |
| `--public-base-url` | None | Base URL written into uploaded image segments. |
| `--resource-dir` | `.onebot-v11-web-debugger/resources` | Directory for uploaded resources. |
| `--max-upload-mib` | `32` | Maximum JSON upload request body size in MiB. |

## Image Uploads and Remote NoneBot

When you upload an image from the browser, the debugger stores it under
`--resource-dir` and sends a OneBot image segment whose `file` and `url` fields
point to the debugger's HTTP resource endpoint.

If NoneBot runs in another container, VM, or machine, `127.0.0.1` from the
NoneBot process may not be the debugger. In that case, pass a URL that NoneBot
can reach:

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000 \
  --public-base-url http://host.docker.internal:8088
```

`--public-base-url` only affects the URL sent to NoneBot and plugins. The
browser still previews uploaded images through the debugger's current Web
origin.

For larger base64 upload payloads:

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --max-upload-mib 128
```

## Protocol Flow

1. The debugger connects to the configured reverse WebSocket URL.
2. It sends OneBot v11-style handshake headers:
   `X-Self-ID`, `X-Client-Role: Universal`, and optional bearer token.
3. After connection, it sends a minimal lifecycle connect meta event.
4. The browser submits a private or group message.
5. The debugger builds a OneBot v11 message event with array-format segments.
6. NoneBot receives the event through `nonebot-adapter-onebot.v11`.
7. Plugins respond by sending OneBot v11 action requests.
8. The debugger handles supported actions, returns OneBot-style responses, and
   renders the interaction in the browser.
9. Unsupported actions receive a failed OneBot-style response and remain visible
   in the protocol console.

## Compatibility Notes

The debugger focuses on message debugging. The generated event shape includes
the fields expected by common OneBot v11 message handlers, including `time`,
`self_id`, `post_type`, `message_type`, `sub_type`, `message_id`, `user_id`,
`message`, `raw_message`, `font`, and `sender`. Group messages also include
`group_id`.

The `message` field uses array-format segments. `raw_message` is generated from
the same segments using CQ-code serialization for compatibility, but CQ-code
string parsing is not the primary input path.

Incoming bot messages are normalized for rendering. Text and image segments are
rendered directly; unknown segments are displayed as JSON so plugin behavior can
still be inspected.

This debugger does not emulate a real bot account, friend list, group list,
member list, permissions, or platform-specific state. Plugins that require extra
OneBot APIs will show unsupported action entries until those mocks are added.

## Development

Install development dependencies:

```bash
uv venv
uv pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

Run linting:

```bash
ruff check .
```

Build distributions:

```bash
uv build
```

## Project Structure

```text
src/onebot_v11_web_debugger/
  cli.py       Command-line entry point.
  client.py    Reverse WebSocket client.
  config.py    Runtime configuration.
  protocol.py  OneBot v11 event/action helpers.
  server.py    aiohttp server, upload handling, and bridge orchestration.
  ui.py        Embedded browser UI.
tests/         Protocol, server, and reverse WebSocket tests.
docs/          Design notes and project specifications.
```

## Roadmap

- More configurable mocks for OneBot v11 APIs.
- Notice, request, and additional meta event simulation.
- Optional heartbeat events.
- Named fixtures and replayable debug sessions.
- Multiple bot/self ID workflows.
- Timeline import/export.

## License

MIT
