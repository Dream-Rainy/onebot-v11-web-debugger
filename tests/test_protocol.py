from onebot_v11_web_debugger.protocol import (
    INT32_MAX,
    MessageIdGenerator,
    build_handshake_headers,
    build_lifecycle_connect_event,
    build_message_event,
    handle_action_request,
    segments_to_cq,
)


def test_handshake_headers_without_token() -> None:
    assert build_handshake_headers("10000") == {
        "X-Self-ID": "10000",
        "X-Client-Role": "Universal",
    }


def test_handshake_headers_with_token() -> None:
    assert build_handshake_headers("10000", "secret") == {
        "X-Self-ID": "10000",
        "X-Client-Role": "Universal",
        "Authorization": "Bearer secret",
    }


def test_lifecycle_connect_event() -> None:
    event = build_lifecycle_connect_event(self_id="10000", timestamp=123)

    assert event == {
        "time": 123,
        "self_id": "10000",
        "post_type": "meta_event",
        "meta_event_type": "lifecycle",
        "sub_type": "connect",
    }


def test_build_private_message_event_uses_array_segments_and_int_id() -> None:
    event = build_message_event(
        {
            "message_type": "private",
            "user_id": "42",
            "text": "/ping",
            "image": {"file": "http://127.0.0.1:8088/api/resource?name=a.png"},
        },
        self_id="10000",
        message_id=7,
        timestamp=123,
    )

    assert event["post_type"] == "message"
    assert event["message_type"] == "private"
    assert event["message_id"] == 7
    assert isinstance(event["message_id"], int)
    assert event["user_id"] == 42
    assert event["message"] == [
        {"type": "text", "data": {"text": "/ping"}},
        {
            "type": "image",
            "data": {
                "file": "http://127.0.0.1:8088/api/resource?name=a.png",
            },
        },
    ]
    assert event["raw_message"] == (
        "/ping[CQ:image,file=http://127.0.0.1:8088/api/resource?name=a.png]"
    )


def test_build_command_plus_image_event_uses_clean_segments_and_cq_raw_message() -> None:
    event = build_message_event(
        {
            "message_type": "private",
            "user_id": "10000",
            "text": "mai.pic",
            "image": {
                "file": "http://host.docker.internal:8088/api/resource?name=a.png",
                "url": "http://host.docker.internal:8088/api/resource?name=a.png",
                "preview_url": "/api/resource?name=a.png",
                "summary": "",
                "sub_type": 0,
                "filename": "a.png",
                "mime": "image/png",
                "size": 275125,
            },
        },
        self_id="10000",
        message_id=4,
        timestamp=123,
    )

    assert event["message"] == [
        {"type": "text", "data": {"text": "mai.pic"}},
        {
            "type": "image",
            "data": {
                "file": "http://host.docker.internal:8088/api/resource?name=a.png",
                "summary": "",
                "sub_type": 0,
                "url": "http://host.docker.internal:8088/api/resource?name=a.png",
                "file_size": 275125,
            },
        },
    ]
    assert event["raw_message"] == (
        "mai.pic"
        "[CQ:image,file=http://host.docker.internal:8088/api/resource?name=a.png,"
        "summary=,sub_type=0,url=http://host.docker.internal:8088/api/resource?name=a.png,"
        "file_size=275125]"
    )


def test_image_preview_url_is_not_sent_to_onebot() -> None:
    event = build_message_event(
        {
            "message_type": "private",
            "user_id": "42",
            "image": {
                "file": "http://nonebot-visible.test/api/resource?name=a.png",
                "url": "http://nonebot-visible.test/api/resource?name=a.png",
                "preview_url": "/api/resource?name=a.png",
                "summary": "",
                "sub_type": 0,
                "filename": "a.png",
                "mime": "image/png",
                "size": 5,
            },
        },
        self_id="10000",
        message_id=7,
    )

    assert event["message"] == [
        {
            "type": "image",
            "data": {
                "file": "http://nonebot-visible.test/api/resource?name=a.png",
                "summary": "",
                "sub_type": 0,
                "url": "http://nonebot-visible.test/api/resource?name=a.png",
                "file_size": 5,
            },
        }
    ]


def test_direct_message_image_segment_is_sanitized() -> None:
    event = build_message_event(
        {
            "message_type": "private",
            "user_id": "42",
            "message": [
                {"type": "text", "data": {"text": "mai.pic"}},
                {
                    "type": "image",
                    "data": {
                        "file": "http://nonebot-visible.test/api/resource?name=a.png",
                        "url": "http://nonebot-visible.test/api/resource?name=a.png",
                        "preview_url": "/api/resource?name=a.png",
                        "summary": "",
                        "sub_type": 0,
                        "filename": "a.png",
                        "mime": "image/png",
                        "size": 5,
                    },
                },
            ],
        },
        self_id="10000",
        message_id=7,
    )

    assert event["message"] == [
        {"type": "text", "data": {"text": "mai.pic"}},
        {
            "type": "image",
            "data": {
                "file": "http://nonebot-visible.test/api/resource?name=a.png",
                "summary": "",
                "sub_type": 0,
                "url": "http://nonebot-visible.test/api/resource?name=a.png",
                "file_size": 5,
            },
        },
    ]


def test_build_message_event_defaults_to_handshake_self_id() -> None:
    event = build_message_event(
        {"message_type": "private", "user_id": "42", "text": "/ping"},
        self_id="10000",
        message_id=7,
    )

    assert event["self_id"] == "10000"


def test_build_group_message_event() -> None:
    event = build_message_event(
        {
            "message_type": "group",
            "user_id": "42",
            "group_id": "10001",
            "message": [{"type": "text", "data": {"text": "/group"}}],
        },
        self_id="10000",
        message_id=8,
    )

    assert event["message_type"] == "group"
    assert event["group_id"] == 10001
    assert event["message"] == [{"type": "text", "data": {"text": "/group"}}]


def test_segments_to_cq_escapes_text_and_params() -> None:
    assert segments_to_cq(
        [
            {"type": "text", "data": {"text": "a[b]&c"}},
            {"type": "image", "data": {"file": "a,b.png"}},
        ]
    ) == "a&#91;b&#93;&amp;c[CQ:image,file=a&#44;b.png]"


def test_message_id_generator_wraps_inside_int32() -> None:
    ids = MessageIdGenerator(current=INT32_MAX)

    assert ids.next() == INT32_MAX
    assert ids.next() == 1


def test_send_action_response_preserves_echo_and_array_message() -> None:
    ids = MessageIdGenerator()
    response, timeline = handle_action_request(
        {
            "action": "send_msg",
            "params": {
                "message_type": "private",
                "user_id": 42,
                "message": [{"type": "text", "data": {"text": "pong"}}],
            },
            "echo": "abc",
        },
        self_id="10000",
        message_ids=ids,
    )

    assert response == {
        "status": "ok",
        "retcode": 0,
        "data": {"message_id": 1},
        "echo": "abc",
    }
    assert timeline["supported"] is True
    assert timeline["message"] == [{"type": "text", "data": {"text": "pong"}}]


def test_get_login_info_action() -> None:
    response, timeline = handle_action_request(
        {"action": "get_login_info", "echo": "login"},
        self_id="10000",
        message_ids=MessageIdGenerator(),
    )

    assert response["status"] == "ok"
    assert response["data"] == {"user_id": 10000, "nickname": "Web Debug Bot"}
    assert response["echo"] == "login"
    assert timeline["supported"] is True


def test_get_friend_list_action_returns_default_user() -> None:
    response, timeline = handle_action_request(
        {"action": "get_friend_list", "echo": "friends"},
        self_id="10000",
        default_user_id="4242",
        message_ids=MessageIdGenerator(),
    )

    assert response == {
        "status": "ok",
        "retcode": 0,
        "data": [{"user_id": 4242, "nickname": "User 4242", "remark": ""}],
        "echo": "friends",
    }
    assert timeline["supported"] is True
    assert timeline["data"] == response["data"]


def test_unsupported_action_returns_failed_response() -> None:
    response, timeline = handle_action_request(
        {"action": "get_group_member_info", "params": {"group_id": 1}, "echo": "x"},
        self_id="10000",
        message_ids=MessageIdGenerator(),
    )

    assert response["status"] == "failed"
    assert response["retcode"] == 10002
    assert response["echo"] == "x"
    assert timeline["supported"] is False
