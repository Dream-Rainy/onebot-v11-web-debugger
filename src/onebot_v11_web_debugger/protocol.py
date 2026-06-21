"""Small OneBot v11 protocol helpers used by the debugger."""

from __future__ import annotations

import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

INT32_MAX = 2_147_483_647


@dataclass(slots=True)
class MessageIdGenerator:
    """Generate positive int32 message IDs for a single debug session."""

    current: int = 1

    def next(self) -> int:
        message_id = self.current
        self.current += 1
        if self.current > INT32_MAX:
            self.current = 1
        return message_id


def build_handshake_headers(self_id: str, access_token: str | None = None) -> dict[str, str]:
    """Build reverse WebSocket headers expected by OneBot v11 adapters."""

    headers = {
        "X-Self-ID": str(self_id),
        "X-Client-Role": "Universal",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    return headers


def build_lifecycle_connect_event(*, self_id: str, timestamp: int | None = None) -> dict[str, Any]:
    """Build the minimal lifecycle connect meta event sent after WS connection."""

    return {
        "time": int(timestamp or time.time()),
        "self_id": str(self_id),
        "post_type": "meta_event",
        "meta_event_type": "lifecycle",
        "sub_type": "connect",
    }


def build_message_event(
    payload: Mapping[str, Any],
    *,
    self_id: str,
    message_id: int,
    timestamp: int | None = None,
) -> dict[str, Any]:
    """Build a OneBot v11 private or group message event from UI payload."""

    message_type = str(payload.get("message_type") or "private")
    if message_type not in {"private", "group"}:
        raise ValueError("message_type must be 'private' or 'group'.")

    event_self_id = str(payload.get("self_id") or self_id)
    user_id = coerce_id(payload.get("user_id") or "10000")
    segments = message_from_payload(payload)
    raw_message = str(payload.get("raw_message") or segments_to_cq(segments))
    sender = payload.get("sender")
    if not isinstance(sender, Mapping):
        sender = {"user_id": user_id, "nickname": f"User {user_id}"}

    event: dict[str, Any] = {
        "time": int(timestamp or time.time()),
        "self_id": event_self_id,
        "post_type": "message",
        "message_type": message_type,
        "sub_type": str(payload.get("sub_type") or "normal"),
        "message_id": message_id,
        "user_id": user_id,
        "message": segments,
        "raw_message": raw_message,
        "font": int(payload.get("font") or 0),
        "sender": dict(sender),
    }

    if message_type == "group":
        event["group_id"] = coerce_id(payload.get("group_id") or "10000")
    return event


def message_from_payload(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return array-format OneBot v11 message segments from a UI payload."""

    if "message" in payload:
        return normalize_message(payload["message"])

    segments: list[dict[str, Any]] = []
    text = payload.get("text")
    if isinstance(text, str) and text:
        segments.append({"type": "text", "data": {"text": text}})

    image = payload.get("image")
    if isinstance(image, Mapping):
        segments.append(image_segment(image))
    elif isinstance(image, str) and image:
        segments.append({"type": "image", "data": {"file": image, "url": image}})

    images = payload.get("images")
    if isinstance(images, list):
        for item in images:
            if isinstance(item, Mapping):
                segments.append(image_segment(item))

    return segments


def normalize_message(message: Any) -> list[dict[str, Any]]:
    """Normalize strings, dict segments, and iterable segments to array format."""

    if isinstance(message, str):
        return [{"type": "text", "data": {"text": message}}]
    if isinstance(message, Mapping):
        return [normalize_segment(message)]
    if isinstance(message, Iterable):
        return [normalize_segment(segment) for segment in message]
    return [{"type": "text", "data": {"text": str(message)}}]


def normalize_segment(segment: Any) -> dict[str, Any]:
    if isinstance(segment, Mapping):
        type_ = str(segment.get("type") or "text")
        data = segment.get("data")
        if not isinstance(data, Mapping):
            data = {"text": str(segment.get("text") or "")}
        if type_ == "image":
            return image_segment(data)
        return {"type": type_, "data": dict(data)}

    type_ = str(getattr(segment, "type", "text"))
    data = getattr(segment, "data", {})
    if not isinstance(data, Mapping):
        data = {"text": str(segment)}
    return {"type": type_, "data": dict(data)}


def image_segment(image: Mapping[str, Any]) -> dict[str, Any]:
    file = str(image.get("file") or image.get("url") or image.get("name") or "image")
    data: dict[str, Any] = {"file": file}
    for key in ("summary", "sub_type", "url", "file_size", "cache", "proxy", "timeout"):
        if key in image and image[key] is not None:
            data[key] = image[key]
    if "file_size" not in data and image.get("size") is not None:
        data["file_size"] = image["size"]
    return {"type": "image", "data": data}


def segments_to_cq(segments: Iterable[Mapping[str, Any]]) -> str:
    """Serialize array-format segments to a OneBot v11 raw_message string."""

    parts: list[str] = []
    for segment in segments:
        type_ = str(segment.get("type") or "text")
        data = segment.get("data")
        if not isinstance(data, Mapping):
            data = {}
        if type_ == "text":
            parts.append(escape_cq_text(str(data.get("text") or "")))
            continue

        params = ",".join(
            f"{key}={escape_cq_param(value)}"
            for key, value in data.items()
            if value is not None
        )
        parts.append(f"[CQ:{type_},{params}]" if params else f"[CQ:{type_}]")
    return "".join(parts)


def escape_cq_text(value: str) -> str:
    return value.replace("&", "&amp;").replace("[", "&#91;").replace("]", "&#93;")


def escape_cq_param(value: Any) -> str:
    return escape_cq_text(str(value)).replace(",", "&#44;")


def handle_action_request(
    request: Mapping[str, Any],
    *,
    self_id: str,
    default_user_id: str = "10000",
    message_ids: MessageIdGenerator,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Handle a OneBot v11 action request and return response plus timeline item."""

    action = str(request.get("action") or "")
    params = request.get("params")
    if not isinstance(params, Mapping):
        params = {}
    echo = request.get("echo")

    timeline = {
        "type": "action",
        "direction": "out",
        "action": action,
        "params": dict(params),
        "echo": echo,
        "raw": dict(request),
    }

    if action in {"send_msg", "send_private_msg", "send_group_msg"}:
        message_id = message_ids.next()
        message = normalize_message(params.get("message", ""))
        timeline.update(
            {
                "message_id": message_id,
                "message": message,
                "message_type": params.get("message_type") or _message_type_for_action(action),
                "user_id": params.get("user_id"),
                "group_id": params.get("group_id"),
                "supported": True,
            }
        )
        return action_response({"message_id": message_id}, echo=echo), timeline

    if action == "get_login_info":
        data = {"user_id": coerce_id(self_id), "nickname": "Web Debug Bot"}
        timeline.update({"supported": True, "data": data})
        return action_response(data, echo=echo), timeline

    if action == "get_friend_list":
        data = [
            {
                "user_id": coerce_id(default_user_id),
                "nickname": f"User {default_user_id}",
                "remark": "",
            }
        ]
        timeline.update({"supported": True, "data": data})
        return action_response(data, echo=echo), timeline

    timeline.update({"supported": False})
    return action_response(
        None,
        echo=echo,
        ok=False,
        retcode=10002,
        message=f"Unsupported action: {action or '<empty>'}",
    ), timeline


def action_response(
    data: Any,
    *,
    echo: Any = None,
    ok: bool = True,
    retcode: int = 0,
    message: str | None = None,
) -> dict[str, Any]:
    response = {
        "status": "ok" if ok else "failed",
        "retcode": retcode,
        "data": data,
    }
    if message:
        response["message"] = message
        response["wording"] = message
    if echo is not None:
        response["echo"] = echo
    return response


def coerce_id(value: Any) -> int | str:
    text = str(value)
    if text.isdigit():
        return int(text)
    return text


def _message_type_for_action(action: str) -> str | None:
    if action == "send_private_msg":
        return "private"
    if action == "send_group_msg":
        return "group"
    return None
