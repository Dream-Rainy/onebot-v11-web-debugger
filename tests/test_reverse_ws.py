from __future__ import annotations

import asyncio
from typing import Any

import pytest
from aiohttp import web

from onebot_v11_web_debugger.client import ReverseWebSocketClient
from onebot_v11_web_debugger.protocol import action_response


@pytest.mark.asyncio
async def test_reverse_ws_sends_headers_lifecycle_and_action_response(
    unused_tcp_port: int,
) -> None:
    received: dict[str, Any] = {"headers": {}, "packets": []}

    async def ws_handler(request: web.Request) -> web.WebSocketResponse:
        received["headers"] = dict(request.headers)
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        lifecycle = await ws.receive_json()
        received["packets"].append(lifecycle)
        await ws.send_json({})
        await ws.send_json({"action": "get_login_info", "echo": "login"})
        response = await ws.receive_json()
        received["packets"].append(response)
        await ws.close()
        return ws

    app = web.Application()
    app.router.add_get("/ws", ws_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", unused_tcp_port)
    await site.start()

    published: list[dict[str, Any]] = []

    async def publish(payload: dict[str, Any]) -> None:
        published.append(payload)

    async def handle_action(payload: dict[str, Any]) -> dict[str, Any]:
        assert payload == {"action": "get_login_info", "echo": "login"}
        return action_response({"user_id": 10000, "nickname": "Web Debug Bot"}, echo="login")

    client = ReverseWebSocketClient(
        url=f"ws://127.0.0.1:{unused_tcp_port}/ws",
        self_id="10000",
        access_token="secret",
        reconnect_interval=60,
        handle_action=handle_action,
        publish=publish,
    )
    task = asyncio.create_task(client.run())
    try:
        for _ in range(50):
            if len(received["packets"]) >= 2:
                break
            await asyncio.sleep(0.02)
    finally:
        await client.close()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await runner.cleanup()

    assert received["headers"]["X-Self-ID"] == "10000"
    assert received["headers"]["X-Client-Role"] == "Universal"
    assert received["headers"]["Authorization"] == "Bearer secret"
    assert received["packets"][0]["post_type"] == "meta_event"
    assert received["packets"][0]["meta_event_type"] == "lifecycle"
    assert received["packets"][0]["sub_type"] == "connect"
    assert received["packets"][1] == {
        "status": "ok",
        "retcode": 0,
        "data": {"user_id": 10000, "nickname": "Web Debug Bot"},
        "echo": "login",
    }
    assert any(item.get("status") == "connected" for item in published)
    assert not any(item.get("raw") == {} for item in published)
