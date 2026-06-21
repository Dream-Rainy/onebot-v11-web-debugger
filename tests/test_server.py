from pathlib import Path

from onebot_v11_web_debugger.config import Config
from onebot_v11_web_debugger.server import OneBotV11WebDebugger, create_app, sanitize_filename
from onebot_v11_web_debugger.ui import render_index


def test_save_upload_serves_absolute_debugger_url(tmp_path: Path) -> None:
    config = Config(
        connect_url="ws://nonebot/ws",
        host="127.0.0.1",
        port=8099,
        resource_dir=tmp_path,
    )
    debugger = OneBotV11WebDebugger(config)
    image = debugger.save_upload(
        {
            "filename": "hello image.png",
            "mime": "image/png",
            "data": "data:image/png;base64,aGVsbG8=",
        }
    )

    assert image["mime"] == "image/png"
    assert image["size"] == 5
    assert image["file_size"] == 5
    assert image["summary"] == ""
    assert image["sub_type"] == 0
    assert image["url"].startswith("http://127.0.0.1:8099/api/resource?name=")
    assert image["preview_url"].startswith("/api/resource?name=")
    stored_name = image["url"].split("name=", 1)[1]
    assert (tmp_path / stored_name).read_bytes() == b"hello"


def test_save_upload_uses_public_base_url(tmp_path: Path) -> None:
    config = Config(
        connect_url="ws://nonebot/ws",
        public_base_url="http://debugger.example.test:8088/",
        resource_dir=tmp_path,
    )
    debugger = OneBotV11WebDebugger(config)
    image = debugger.save_upload(
        {
            "filename": "a.png",
            "mime": "image/png",
            "data": "data:image/png;base64,aGVsbG8=",
        }
    )

    assert image["url"].startswith("http://debugger.example.test:8088/api/resource?name=")
    assert image["file"].startswith("http://debugger.example.test:8088/api/resource?name=")
    assert image["preview_url"].startswith("/api/resource?name=")


def test_sanitize_filename() -> None:
    assert sanitize_filename("../hello image.png") == "hello-image.png"
    assert sanitize_filename("???") == "upload.bin"


def test_render_index_contains_runtime_config() -> None:
    html = render_index(
        Config(
            connect_url="ws://nonebot/ws",
            self_id="10000",
            public_base_url="http://host.docker.internal:8088",
        )
    )

    assert "OneBot v11 Web Debugger" in html
    assert '"/api/inject"' in html
    assert '"10000"' in html
    assert "Clear image" in html
    assert "Clear chat" in html
    assert 'id="console-shell"' in html
    assert 'id="main-splitter"' in html
    assert 'id="console-resizer"' in html
    assert 'id="messages"' in html
    assert "chatEvents" in html
    assert "consoleEvents" in html
    assert "routeEvent(payload)" in html
    assert "base64://" in html
    assert "preview_url" in html
    assert '"publicBaseUrl":"http://host.docker.internal:8088"' in html
    assert "publicResource" in html
    assert "debugger.sidebarWidth" in html
    assert "debugger.consoleHeight" in html
    assert "bindResize" in html
    assert 'id="image-preview"' in html
    assert "openImagePreview" in html
    assert "eventSegments(event)" in html
    assert "eventSummary(event)" in html
    assert "white-space: pre-wrap" in html
    assert "grid-auto-rows: max-content" in html
    assert "function displayText(value)" in html
    assert ".replace(/\\\\n/g, \"\\n\");" in html


def test_create_app_uses_configured_max_request_body_size() -> None:
    app = create_app(Config(connect_url="ws://nonebot/ws", max_request_body_size=64 * 1024 * 1024))

    assert app._client_max_size == 64 * 1024 * 1024
