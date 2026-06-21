"""Runtime configuration for the OneBot v11 Web debugger."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class Config:
    """Configuration for the standalone debugger process."""

    connect_url: str
    host: str = "127.0.0.1"
    port: int = 8088
    self_id: str = "debug-bot"
    access_token: str | None = None
    public_base_url: str | None = None
    resource_dir: Path = field(default_factory=lambda: Path(".onebot-v11-web-debugger/resources"))
    index_path: str = "/"
    inject_path: str = "/api/inject"
    upload_path: str = "/api/upload"
    resource_path: str = "/api/resource"
    browser_ws_path: str = "/ws"
    default_user_id: str = "10000"
    default_group_id: str = "10000"
    reconnect_interval: float = 2.0
    max_request_body_size: int = 32 * 1024 * 1024

    def __post_init__(self) -> None:
        self.index_path = normalize_path(self.index_path)
        self.inject_path = normalize_path(self.inject_path)
        self.upload_path = normalize_path(self.upload_path)
        self.resource_path = normalize_path(self.resource_path)
        self.browser_ws_path = normalize_path(self.browser_ws_path)

    def base_url(self) -> str:
        if self.public_base_url:
            return self.public_base_url.rstrip("/")
        return f"http://{self.host}:{self.port}"

    def resource_url(self, name: str) -> str:
        return f"{self.base_url()}{self.resource_path}?name={name}"


def normalize_path(path: str) -> str:
    path = path.strip() or "/"
    if not path.startswith("/"):
        path = f"/{path}"
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    return path
