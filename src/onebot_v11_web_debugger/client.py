"""Reverse WebSocket client for OneBot v11."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from aiohttp import ClientSession, ClientWebSocketResponse, WSMsgType

from .protocol import build_handshake_headers, build_lifecycle_connect_event

JsonHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any] | None]]
Publish = Callable[[dict[str, Any]], Awaitable[None]]


class ReverseWebSocketClient:
    """Maintain a reverse WebSocket connection to NoneBot."""

    def __init__(
        self,
        *,
        url: str,
        self_id: str,
        access_token: str | None,
        reconnect_interval: float,
        handle_action: JsonHandler,
        publish: Publish,
    ) -> None:
        self.url = url
        self.self_id = self_id
        self.access_token = access_token
        self.reconnect_interval = reconnect_interval
        self.handle_action = handle_action
        self.publish = publish
        self._closed = asyncio.Event()
        self._connected = asyncio.Event()
        self._send_lock = asyncio.Lock()
        self._ws: ClientWebSocketResponse | None = None

    @property
    def connected(self) -> bool:
        return self._connected.is_set() and self._ws is not None and not self._ws.closed

    async def run(self) -> None:
        self._closed.clear()
        while not self._closed.is_set():
            headers = build_handshake_headers(self.self_id, self.access_token)
            try:
                async with ClientSession() as session:
                    async with session.ws_connect(self.url, headers=headers) as ws:
                        self._ws = ws
                        self._connected.set()
                        await self.publish({"type": "status", "status": "connected"})
                        lifecycle = build_lifecycle_connect_event(self_id=self.self_id)
                        await self.send_json(lifecycle)
                        await self.publish({"type": "event", "direction": "in", "raw": lifecycle})
                        await self._receive_loop(ws)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                await self.publish(
                    {
                        "type": "status",
                        "status": "disconnected",
                        "error": str(exc),
                    }
                )
            finally:
                self._connected.clear()
                self._ws = None

            if not self._closed.is_set():
                await asyncio.sleep(self.reconnect_interval)

    async def close(self) -> None:
        self._closed.set()
        if self._ws is not None and not self._ws.closed:
            await self._ws.close()

    async def send_json(self, payload: Mapping[str, Any]) -> None:
        if not self.connected or self._ws is None:
            raise RuntimeError("OneBot reverse WebSocket is not connected.")
        async with self._send_lock:
            await self._ws.send_json(dict(payload))

    async def _receive_loop(self, ws: ClientWebSocketResponse) -> None:
        async for message in ws:
            if message.type == WSMsgType.TEXT:
                try:
                    payload = message.json()
                    if not isinstance(payload, dict):
                        raise ValueError("WebSocket JSON payload must be an object.")
                except Exception as exc:
                    await self.publish(
                        {"type": "error", "message": f"Malformed action request: {exc}"}
                    )
                    continue
                if not payload:
                    continue
                await self.publish({"type": "packet", "direction": "out", "raw": payload})
                response = await self.handle_action(payload)
                if response is not None:
                    await self.send_json(response)
                    await self.publish({"type": "packet", "direction": "in", "raw": response})
            elif message.type == WSMsgType.ERROR:
                error = ws.exception()
                await self.publish({"type": "error", "message": str(error or "WebSocket error")})
                break
