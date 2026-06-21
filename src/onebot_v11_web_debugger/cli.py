"""Command-line entry point."""

from __future__ import annotations

import argparse
from pathlib import Path

from aiohttp import web

from .config import Config
from .server import create_app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run a OneBot v11 Web debugger.")
    parser.add_argument("--connect", required=True, help="OneBot v11 reverse WebSocket URL.")
    parser.add_argument("--host", default="127.0.0.1", help="Web server host.")
    parser.add_argument("--port", default=8088, type=int, help="Web server port.")
    parser.add_argument("--self-id", default="debug-bot", help="Bot self ID for the handshake.")
    parser.add_argument("--access-token", default=None, help="OneBot access token.")
    parser.add_argument(
        "--public-base-url",
        default=None,
        help="Base URL reachable by the NoneBot process for uploaded resources.",
    )
    parser.add_argument(
        "--resource-dir",
        default=Path(".onebot-v11-web-debugger/resources"),
        type=Path,
        help="Directory used for uploaded resources.",
    )
    parser.add_argument(
        "--max-upload-mib",
        default=32,
        type=int,
        help="Maximum JSON upload request body size in MiB.",
    )
    args = parser.parse_args(argv)

    config = Config(
        connect_url=args.connect,
        host=args.host,
        port=args.port,
        self_id=args.self_id,
        access_token=args.access_token,
        public_base_url=args.public_base_url,
        resource_dir=args.resource_dir,
        max_request_body_size=args.max_upload_mib * 1024 * 1024,
    )
    web.run_app(create_app(config), host=config.host, port=config.port)


if __name__ == "__main__":  # pragma: no cover
    main()
