# OneBot v11 Web Debugger Design

Date: 2026-06-21

## Goal

Pivot the project from a custom NoneBot adapter into an independent OneBot v11 Web debugger. The debugger should run as a standalone Web server, connect to a NoneBot application through OneBot v11 reverse WebSocket, and let the browser simulate user messages while rendering bot replies.

The main reason for the pivot is adapter identity. Plugins that use SAA, uniseg, or direct `nonebot.adapters.onebot.v11` types do not treat a custom `web` adapter as OneBot v11, even if its message payloads look similar. With this design, NoneBot keeps using the real OneBot v11 adapter, so existing OneBot v11 plugin compatibility comes from the normal adapter path.

## Previous Direction

The earlier design built `nonebot-adapter-web`, a Web-native NoneBot adapter with a thin OneBot v11-style bridge. That approach is useful for simple matcher debugging, but it cannot provide real OneBot v11 adapter compatibility because the bot, event, message, and adapter classes remain custom `web` classes.

This design supersedes that direction for future implementation work.

## MVP Scope

In scope:

- Start an independent local Web server with a browser debugging console.
- Connect from the debugger to NoneBot using OneBot v11 reverse WebSocket.
- Simulate private and group message events.
- Send the reverse WebSocket handshake headers expected by OneBot v11 adapters.
- Send a minimal `meta_event.lifecycle.connect` event after connection.
- Support text input and image URL/upload input from the browser.
- Send OneBot v11 `message` events to NoneBot.
- Receive OneBot v11 action requests from NoneBot.
- Implement `send_msg`, `send_private_msg`, `send_group_msg`, and `get_login_info`.
- Return clear unsupported responses for other actions.
- Render incoming simulated events, outgoing bot messages, action requests, action responses, raw JSON, and connection state in the UI.

Out of scope for the MVP:

- Full OneBot v11 API coverage.
- Notice, request, and meta event simulation beyond the minimal lifecycle connect event.
- Heartbeat event simulation in the first implementation pass.
- Forward message construction.
- Real platform state, permission, friend, group, or member management.
- Multi-connection orchestration.
- Public deployment or authentication.
- Replacing `nonebot-adapter-onebot`.

## Architecture

The debugger has three main layers:

- Web UI: a browser console for composing events and viewing the timeline.
- Debugger server: local HTTP/WebSocket service, upload handling, session state, and OneBot v11 packet construction.
- OneBot v11 reverse WebSocket client: persistent connection from the debugger to the NoneBot OneBot v11 adapter endpoint.

NoneBot is no longer embedded in this project. A user runs their own NoneBot app with `nonebot-adapter-onebot` registered, then starts the debugger and points it at the reverse WebSocket URL exposed by that app.

## Components

### Server

The server owns local configuration, the browser UI routes, upload/resource routes, and the timeline stream. It should be runnable from a simple command such as:

```bash
onebot-v11-web-debugger --connect ws://127.0.0.1:8080/onebot/v11/ws
```

The exact command name can be finalized during implementation, but the package should expose a normal console script.

Uploaded image files should be exposed through the debugger's own HTTP resource URLs. Event image segments should use URLs that the NoneBot process and plugins can access. Local filesystem paths are only acceptable when the debugger and NoneBot process share the same filesystem and the user explicitly chooses that mode later.

### Reverse WebSocket Client

The client connects to the configured OneBot v11 reverse WebSocket URL and maintains connection state for the UI. It is responsible for:

- Sending handshake headers such as `X-Self-ID` and `X-Client-Role: Universal`.
- Sending `Authorization: Bearer <token>` when an access token is configured.
- Reconnect behavior with visible status.
- Sending a minimal lifecycle `connect` meta event once the connection is established.
- Sending event packets produced by the Web UI.
- Receiving action request packets from NoneBot.
- Sending action response packets back to NoneBot.
- Logging raw packets to the timeline.

The client should not wait for the first user message to establish bot identity. The configured `self_id` belongs in the reverse WebSocket handshake as well as in generated event JSON.

### Event Builder

The event builder constructs OneBot v11-compatible JSON events. The MVP event shapes are:

- private message event
- group message event

Required fields should include `time`, `self_id`, `post_type`, `message_type`, `sub_type`, `message_id`, `user_id`, `message`, `raw_message`, `font`, and `sender`. Group events also include `group_id`.

The `message` field should use OneBot v11 array message format: a list of objects with `type` and `data`. CQ code string serialization is out of scope for the MVP.

Generated `message_id` values should be positive 32-bit integers. A per-session incrementing counter is sufficient for the MVP and is more compatible with older plugins than UUID strings.

### Lifecycle Event Builder

After a successful reverse WebSocket connection, the debugger should send one minimal lifecycle meta event:

- `post_type`: `meta_event`
- `meta_event_type`: `lifecycle`
- `sub_type`: `connect`
- `self_id`: configured bot ID
- `time`: current timestamp

Other meta events remain out of scope for the MVP.

### Action Handler

The action handler processes action requests received from NoneBot.

Supported actions:

- `send_msg`
- `send_private_msg`
- `send_group_msg`
- `get_login_info`

For send actions, the handler should normalize the outgoing OneBot v11 message segments, append a rendered message to the UI timeline, and return a successful response with a generated `message_id`.

The handler should expect and preserve array message format for outgoing messages. If a string message is received from an action request, it can be rendered as plain text for resilience, but array format is the primary supported path.

For `get_login_info`, the handler returns the configured bot `self_id` and a debug nickname.

Unsupported actions should return a OneBot-style failed response and be displayed in the UI with the original action name, params, and echo value.

### Web UI

The UI remains a debugging console rather than a landing page. It should include:

- Reverse WebSocket connection status.
- Context selector for private/group events.
- Inputs for `self_id`, `user_id`, and `group_id` when applicable.
- Text input.
- Image URL and image upload input.
- Send button.
- Timeline with simulated user events, bot send actions, unsupported actions, errors, and raw JSON.

The UI should make unsupported behavior visible instead of hiding it. This is important because many plugins call extra OneBot APIs, and seeing those calls helps decide which action mocks to add next.

## Protocol Flow

1. User starts their NoneBot app with `nonebot-adapter-onebot.v11`.
2. User starts the debugger with the reverse WebSocket URL.
3. Debugger connects to NoneBot as a OneBot v11 implementation, including `X-Self-ID`, `X-Client-Role: Universal`, and optional bearer token headers.
4. Debugger sends a minimal lifecycle connect meta event.
5. Browser opens the debugger UI.
6. User submits a private or group message.
7. Debugger builds a OneBot v11 message event with array-format message segments and sends it over the reverse WebSocket.
8. NoneBot receives the event through the real OneBot v11 adapter.
9. Plugins handle the event using their existing v11-compatible code paths.
10. When plugins call send APIs, NoneBot sends action requests over the WebSocket.
11. Debugger handles supported actions, shows the bot output, and returns action responses.
12. Unsupported actions are logged and answered with a failed response.

## Compatibility Boundary

The debugger aims to be compatible with the OneBot v11 protocol surface needed for message debugging, not to be a full platform implementation.

Compatibility promises for the MVP:

- NoneBot sees the real OneBot v11 adapter.
- OneBot v11 message events have the expected JSON shape.
- Common OneBot v11 message segments pass through as array-format segments.
- The reverse WebSocket handshake includes the self ID, client role, and optional access token expected by the adapter.
- A minimal lifecycle connect meta event is sent after connection.
- SAA and uniseg can target the OneBot v11 adapter path because adapter identity is no longer custom.
- Common send actions return successful OneBot-style responses.

Non-promises:

- The debugger does not emulate real account state.
- The debugger does not guarantee every OneBot v11 API works.
- The debugger does not guarantee exact behavior for platform-specific edge cases.
- The debugger does not support plugins that require real group/member/friend state without additional mocks.
- The debugger does not send periodic heartbeat events in the MVP. Users should avoid configurations or plugins that require heartbeat-based liveness checks until heartbeat support is added.

## Error Handling

- If the reverse WebSocket is disconnected, the UI should block sending new events and show the connection state.
- If authentication fails, the UI should show the failure and recommend checking the access token.
- Invalid input should be rejected before event dispatch when possible.
- Malformed packets from NoneBot should be logged as raw errors without crashing the server.
- Unsupported actions should receive structured failure responses, preserving `echo` when present.
- Upload failures should produce clear UI errors.
- Image resources should be served through reachable HTTP URLs, and the UI should warn when it cannot produce a URL suitable for the configured connection.
- Unknown message segments should render as raw JSON instead of breaking the timeline.

## Testing

Unit tests:

- Build private message events.
- Build group message events.
- Build the minimal lifecycle connect meta event.
- Build reverse WebSocket handshake headers with and without access token.
- Build text and image message segment arrays.
- Generate positive 32-bit integer message IDs.
- Normalize outgoing send action messages.
- Generate successful responses for supported actions.
- Generate failed responses for unsupported actions.
- Preserve `echo` in action responses.

Integration tests:

- Start a test reverse WebSocket server or client pair.
- Send a message event through the debugger connection.
- Feed a `send_msg` action request and verify the response.
- Feed an unsupported action request and verify the failure response.

Manual verification:

- Run a sample NoneBot app with `nonebot-adapter-onebot.v11`.
- Connect the debugger through reverse WebSocket.
- Verify the adapter creates the expected bot from handshake headers.
- Verify the lifecycle connect event is visible to bot-connect hooks where applicable.
- Trigger a command matcher from the browser.
- Verify a normal bot reply appears in the UI.
- Verify SAA or uniseg output is routed through the OneBot v11 path.
- Verify an unsupported action is visible in the timeline.
- Verify uploaded image segments use URLs reachable from the NoneBot process.

## Migration Notes

The existing adapter-oriented files can be reused only selectively. Useful pieces include message segment rendering, upload/resource handling, and the browser timeline concept. Adapter-specific pieces such as `Adapter`, `Bot`, and custom `Event` classes should no longer be the core architecture.

Package naming should be revisited during implementation. Keeping the old `nonebot-adapter-web` name would be misleading because the project is no longer a NoneBot adapter.

## Backlog

- Additional notice, request, and meta event simulation.
- Periodic heartbeat events.
- Configurable mock responses for additional OneBot v11 APIs.
- Named test fixtures and replay.
- Multiple bot/self IDs.
- Timeline export/import.
- Better SAA/uniseg-specific manual examples.
- Optional HTTP endpoint mode if a future workflow needs it.
