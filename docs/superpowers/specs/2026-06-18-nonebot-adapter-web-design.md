# nonebot-adapter-web Design

Date: 2026-06-18

## Goal

Build a Web-native NoneBot adapter for interactive message debugging. The first stage focuses on triggering message-based plugins from a browser and rendering bot replies in a OneBot v11-friendly way.

The adapter should not try to become a full OneBot v11 implementation in the first stage. OneBot v11 compatibility is a bridge around the Web-native core, mainly for common message events and message segments.

## References

- NoneBot adapter writing guide: https://nonebot.dev/docs/developer/adapter-writing
- NoneBot adapter base APIs: https://nonebot.dev/docs/api/adapters/
- NoneBot OneBot v11 message APIs: https://onebot.adapters.nonebot.dev/docs/api/v11/message/

## MVP Scope

In scope:

- Trigger command and message matchers from a Web UI.
- Simulate private and group message contexts.
- Support text input.
- Support image input by upload or URL.
- Capture bot replies sent by plugins.
- Render common OneBot v11-style message segments.
- Show raw message/event data for debugging.
- Keep simple single-message fixtures for repeated manual testing.

Out of scope for the MVP:

- Notice, request, and meta events.
- Input-side `at` and `reply` composition.
- Web-specific interactive segments such as buttons or forms.
- Advanced rich text editing.
- Complete OneBot v11 API emulation.
- Multi-bot orchestration.
- Complex replay timelines or timeline diffing.

These out-of-scope items should remain visible as backlog items.

## Architecture

The project is a Python package following the usual NoneBot adapter shape:

- `adapter.py`: adapter registration, debug channel setup, bot lifecycle management.
- `bot.py`: bot implementation, `send` behavior, outgoing message capture.
- `event.py`: message event models for private and group message simulation.
- `message.py`: message and message segment models for the MVP segment set.
- `config.py`: host, port, resource directory, default `self_id`, and debug UI options.
- `bridge/onebot_v11.py`: common OneBot v11 conversion helpers.
- `web/`: HTTP/WebSocket service and static debug UI assets.

The core model is Web-native enough to remain maintainable, but the first visible product behaves like a practical OneBot v11 message debugger.

## Data Flow

1. The user opens the Web debug UI.
2. The user selects a context: private or group, `user_id`, optional `group_id`, and `self_id`.
3. The user submits text and optionally an image.
4. The Web server sends the input to the adapter event injection path.
5. The adapter builds a message event and dispatches it through NoneBot.
6. Plugin matchers handle the event normally.
7. When plugins call `bot.send`, the adapter captures the outgoing message.
8. Captured messages are streamed to the Web UI.
9. The UI renders a OneBot v11-style preview and exposes the raw JSON/debug payload.

## Message Model

The MVP message segment set should stay close to common OneBot v11 segments:

- `text`
- `image`
- `at`
- `reply`
- `face`
- `record`
- `video`
- `file`
- `raw`

Input composition supports only:

- `text`
- `image`

The other segment types are primarily for rendering bot output in the first stage.

Unknown or unsupported segments should render as raw cards instead of failing the whole message.

## OneBot v11 Bridge

The OneBot v11 bridge is intentionally thin in the MVP.

Input-side responsibilities:

- Build v11-like message event payloads from Web text/image inputs.
- Support private and group message contexts.
- Preserve enough raw data for debugging.

Output-side responsibilities:

- Normalize common v11-style message segments for the Web renderer.
- Provide a raw fallback for unknown segment types.
- Avoid forcing Web-native internals to mirror every v11 detail.

The bridge should not own adapter lifecycle, WebSocket handling, or core event dispatch. It is a conversion layer.

## Web UI

The MVP UI is a debugging console, not a product landing page.

Expected controls:

- Context selector for private/group message mode.
- Inputs for `self_id`, `user_id`, and `group_id` when applicable.
- Text command/message input.
- Image upload or image URL input.
- Send button.
- Session timeline showing user inputs and bot outputs.
- Expandable raw JSON/debug data per event and per outgoing message.

Expected rendering:

- Text displays inline with preserved line breaks.
- Images display as previews with source metadata.
- Mentions display as compact labeled tokens.
- Reply segments show a compact reference block when enough data exists, otherwise raw.
- Media/file segments display as downloadable or inspectable resource rows.
- Unknown segments display as raw cards.

## Error Handling

- Invalid context fields should be rejected in the UI before injection when possible.
- Adapter-side validation errors should return structured Web errors.
- Plugin exceptions should remain visible through normal NoneBot logs and should also be surfaced in the debug UI when they can be associated with the current injected event.
- Failed image uploads or inaccessible image URLs should produce clear user-facing errors.
- Unknown message segments should degrade to raw display instead of breaking rendering.

## Testing

Unit tests:

- Message segment creation and serialization.
- Private and group message event construction.
- OneBot v11 bridge conversion for text and image input.
- Renderer normalization for common output segments.
- Raw fallback behavior for unknown segments.

Integration tests:

- Register the adapter in a small NoneBot app.
- Inject a text command and confirm a matcher receives it.
- Inject a text + image message and confirm event contents.
- Capture a plugin `bot.send` reply and verify the Web event stream payload.

Manual verification:

- Start a sample NoneBot project with the adapter.
- Open the Web UI.
- Trigger a command plugin.
- Verify rendered bot output and raw JSON inspection.
- Verify private and group contexts behave differently where expected.

## Backlog

- Input-side `at` and `reply` composition.
- Notice, request, and meta events.
- More complete OneBot v11 API mocking.
- Better fixture management and named replay cases.
- Timeline export/import.
- Multi-bot sessions.
- Advanced rich text composer.
- Web-specific interactive debug controls.
