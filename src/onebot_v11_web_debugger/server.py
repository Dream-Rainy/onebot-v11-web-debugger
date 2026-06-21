"""HTTP server, browser UI, and OneBot bridge orchestration."""

from __future__ import annotations

import asyncio
import base64
import json
import mimetypes
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

from aiohttp import WSMsgType, web

from .client import ReverseWebSocketClient
from .config import Config
from .protocol import MessageIdGenerator, build_message_event, handle_action_request
from .ui import render_index


class OneBotV11WebDebugger:
    """Standalone Web debugger that speaks OneBot v11 reverse WebSocket."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.event_ids = MessageIdGenerator()
        self.sent_message_ids = MessageIdGenerator()
        self.browser_clients: set[web.WebSocketResponse] = set()
        self.reverse_client = ReverseWebSocketClient(
            url=config.connect_url,
            self_id=config.self_id,
            access_token=config.access_token,
            reconnect_interval=config.reconnect_interval,
            handle_action=self.handle_action,
            publish=self.publish,
        )
        self._reverse_task: asyncio.Task[None] | None = None

    def app(self) -> web.Application:
        app = web.Application(client_max_size=self.config.max_request_body_size)
        app.router.add_get(self.config.index_path, self.handle_index)
        app.router.add_post(self.config.inject_path, self.handle_inject)
        app.router.add_post(self.config.upload_path, self.handle_upload)
        app.router.add_get(self.config.resource_path, self.handle_resource)
        app.router.add_get(self.config.browser_ws_path, self.handle_browser_ws)
        app.on_startup.append(self.start)
        app.on_shutdown.append(self.stop)
        return app

    async def start(self, app: web.Application) -> None:
        self.config.resource_dir.mkdir(parents=True, exist_ok=True)
        self._reverse_task = asyncio.create_task(self.reverse_client.run())

    async def stop(self, app: web.Application) -> None:
        await self.reverse_client.close()
        if self._reverse_task is not None:
            self._reverse_task.cancel()
            try:
                await self._reverse_task
            except asyncio.CancelledError:
                pass
        for client in list(self.browser_clients):
            await client.close()

    async def handle_index(self, request: web.Request) -> web.Response:
        return web.Response(
            text=render_index(self.config),
            content_type="text/html",
            charset="utf-8",
            headers={"cache-control": "no-store"},
        )

    async def handle_inject(self, request: web.Request) -> web.Response:
        if not self.reverse_client.connected:
            return json_response(
                {"ok": False, "error": "OneBot reverse WebSocket is not connected."},
                status=503,
            )

        try:
            payload = await read_json_body(request)
            requested_self_id = payload.get("self_id")
            if requested_self_id and str(requested_self_id) != self.config.self_id:
                raise ValueError(
                    "self_id must match the connected bot. Restart the debugger to use another "
                    "self_id."
                )
            event = build_message_event(
                payload,
                self_id=self.config.self_id,
                message_id=self.event_ids.next(),
            )
            await self.reverse_client.send_json(event)
            await self.publish(
                {
                    "type": "event",
                    "direction": "in",
                    "message_id": event["message_id"],
                    "message": event["message"],
                    "raw": event,
                }
            )
        except ValueError as exc:
            return json_response({"ok": False, "error": str(exc)}, status=400)
        except Exception as exc:
            await self.publish({"type": "error", "message": str(exc)})
            return json_response({"ok": False, "error": str(exc)}, status=500)

        return json_response({"ok": True, "event": event})

    async def handle_upload(self, request: web.Request) -> web.Response:
        try:
            payload = await read_json_body(request)
            image = self.save_upload(payload)
        except ValueError as exc:
            return json_response({"ok": False, "error": str(exc)}, status=400)
        return json_response({"ok": True, "image": image})

    async def handle_resource(self, request: web.Request) -> web.Response:
        name = request.query.get("name")
        if not name:
            return web.Response(text="Missing resource name", status=400)

        safe_name = Path(str(name)).name
        file_path = (self.config.resource_dir / safe_name).resolve()
        root = self.config.resource_dir.resolve()
        if root not in file_path.parents and file_path != root:
            return web.Response(text="Invalid resource path", status=400)
        if not file_path.exists() or not file_path.is_file():
            return web.Response(text="Resource not found", status=404)

        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        return web.Response(
            body=file_path.read_bytes(),
            content_type=content_type,
            headers={"cache-control": "no-store"},
        )

    async def handle_browser_ws(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self.browser_clients.add(ws)
        try:
            await ws.send_json(
                {
                    "type": "ready",
                    "config": runtime_config(self.config),
                    "onebotConnected": self.reverse_client.connected,
                }
            )
            async for message in ws:
                if message.type == WSMsgType.TEXT and message.data == "ping":
                    await ws.send_json({"type": "pong"})
        finally:
            self.browser_clients.discard(ws)
        return ws

    async def handle_action(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        response, timeline = handle_action_request(
            payload,
            self_id=self.config.self_id,
            default_user_id=self.config.default_user_id,
            message_ids=self.sent_message_ids,
        )
        await self.publish(timeline)
        return response

    async def publish(self, payload: dict[str, Any]) -> None:
        if not self.browser_clients:
            return

        closed: list[web.WebSocketResponse] = []
        for client in list(self.browser_clients):
            try:
                if client.closed:
                    closed.append(client)
                else:
                    await client.send_json(payload)
            except Exception:
                closed.append(client)
        for client in closed:
            self.browser_clients.discard(client)

    def save_upload(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = payload.get("url")
        if isinstance(url, str) and url:
            return {"file": url, "url": url, "filename": Path(url).name or "image"}

        data_url = payload.get("data")
        if not isinstance(data_url, str) or not data_url:
            raise ValueError("Upload payload must include either 'url' or base64 'data'.")

        match = re.match(r"^data:(?P<mime>[-\w.+/]+);base64,(?P<data>.+)$", data_url, re.S)
        if not match:
            raise ValueError("Image data must be a base64 data URL.")

        mime = str(payload.get("mime") or match.group("mime"))
        raw = base64.b64decode(match.group("data"), validate=True)
        if not raw:
            raise ValueError("Uploaded image is empty.")

        extension = mimetypes.guess_extension(mime) or ".bin"
        original_name = str(payload.get("filename") or f"upload{extension}")
        safe_original = sanitize_filename(original_name)
        name = f"{uuid4().hex}-{safe_original}"
        if not Path(name).suffix:
            name += extension

        self.config.resource_dir.mkdir(parents=True, exist_ok=True)
        (self.config.resource_dir / name).write_bytes(raw)
        resource_url = self.config.resource_url(name)
        preview_url = f"{self.config.resource_path}?name={name}"
        return {
            "file": resource_url,
            "url": resource_url,
            "preview_url": preview_url,
            "summary": "",
            "sub_type": 0,
            "file_size": len(raw),
            "filename": safe_original,
            "mime": mime,
            "size": len(raw),
        }


def create_app(config: Config) -> web.Application:
    return OneBotV11WebDebugger(config).app()


async def read_json_body(request: web.Request) -> dict[str, Any]:
    if not request.can_read_body:
        return {}
    try:
        data = await request.json()
    except json.JSONDecodeError as exc:
        raise ValueError("Request body must be valid JSON.") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("JSON body must be an object.")
    return data


def sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", Path(filename).name).strip(".-")
    return cleaned or "upload.bin"


def runtime_config(config: Config) -> dict[str, Any]:
    return {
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
    }


def json_response(payload: dict[str, Any], *, status: int = 200) -> web.Response:
    return web.Response(
        text=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        status=status,
        content_type="application/json",
        charset="utf-8",
        headers={"cache-control": "no-store"},
    )
