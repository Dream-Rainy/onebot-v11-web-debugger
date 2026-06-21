# OneBot v11 Web Debugger

[English](README.md)

`onebot-v11-web-debugger` 是一个独立运行的 OneBot v11 反向 WebSocket
网页调试器。它连接到正在运行的 NoneBot 应用，通过浏览器模拟私聊和群聊消息，并在本地
时间线里显示机器人回复、协议包、错误和未支持的 action。

这个项目**不是** NoneBot 适配器。你的 NoneBot 应用仍然应该使用真正的
`nonebot-adapter-onebot.v11`。这样，依赖 SAA、uniseg，或直接依赖
`nonebot.adapters.onebot.v11` 类型的插件，仍然会走正常的 OneBot v11 兼容路径。

## 当前状态

从当前代码来看，项目已经初步完成了 OneBot v11 协议在“消息调试链路”上的适配。它可以
用于测试常见文本/图片消息和简单插件回复，但还不是完整的 OneBot v11 平台模拟器。

当前支持情况：

| 能力 | 状态 |
| --- | --- |
| 反向 WebSocket 连接 | 已支持 |
| `X-Self-ID` 握手头 | 已支持 |
| `X-Client-Role: Universal` 握手头 | 已支持 |
| `Authorization: Bearer <token>` | 已支持 |
| 最小 `meta_event.lifecycle.connect` 事件 | 已支持 |
| 私聊消息事件 | 已支持 |
| 群聊消息事件 | 已支持 |
| 数组格式消息段 | 已支持 |
| 文本消息输入 | 已支持 |
| 图片 URL 输入 | 已支持 |
| 浏览器图片上传 | 已支持 |
| 上传图片 HTTP 资源服务 | 已支持 |
| `send_msg` | 已支持 |
| `send_private_msg` | 已支持 |
| `send_group_msg` | 已支持 |
| `get_login_info` | 已支持 |
| `get_friend_list` | 已支持 |
| 未支持 action 的可见提示 | 已支持 |
| 心跳事件 | 未实现 |
| notice/request 事件模拟 | 未实现 |
| 完整好友/群/成员状态 | 未实现 |
| 完整 OneBot v11 API 覆盖 | 未实现 |

## 功能特性

- 本地网页 UI，用于构造消息事件和查看机器人回复。
- 持久连接到 NoneBot 的 OneBot v11 反向 WebSocket 端点。
- 浏览器内显示连接状态和重连状态。
- 支持私聊/群聊上下文切换，可配置 `self_id`、`user_id`、`group_id`。
- 支持文本、图片 URL 和本地图片上传。
- 上传图片会通过调试器 HTTP 地址暴露，可通过 `--public-base-url` 配成 NoneBot 可访问的
  地址。
- 以聊天气泡形式渲染模拟用户消息和机器人发送动作。
- 协议控制台显示原始协议包、action 请求、action 响应、错误和未支持的 action。
- 会话内生成正 32 位整数 `message_id`，兼容依赖整数消息 ID 的插件。

## 安装

从本地源码安装：

```bash
uv venv
uv pip install -e .
```

安装开发依赖：

```bash
uv pip install -e ".[dev]"
```

如果不使用 `uv`，也可以用普通 Python 包管理工具安装：

```bash
python -m pip install -e .
```

项目需要 Python 3.10 或更高版本。

## 快速开始

1. 启动你的 NoneBot 应用，并启用 `nonebot-adapter-onebot.v11`，确保它提供反向
   WebSocket 端点。

2. 启动调试器并连接到该端点：

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000
```

3. 打开调试器页面：

```text
http://127.0.0.1:8088/
```

4. 在浏览器里发送私聊或群聊消息。NoneBot 会通过真正的 OneBot v11 适配器收到事件，
   机器人发出的已支持 send action 会显示回页面中。

如果 OneBot v11 适配器配置了 access token：

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000 \
  --access-token your-token
```

## CLI 参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--connect` | 必填 | OneBot v11 反向 WebSocket 地址。 |
| `--host` | `127.0.0.1` | 调试器 Web 服务监听地址。 |
| `--port` | `8088` | 调试器 Web 服务端口。 |
| `--self-id` | `debug-bot` | 握手和生成事件中使用的机器人 ID。 |
| `--access-token` | 无 | 可选 OneBot access token。 |
| `--public-base-url` | 无 | 写入上传图片消息段的基础 URL。 |
| `--resource-dir` | `.onebot-v11-web-debugger/resources` | 上传资源保存目录。 |
| `--max-upload-mib` | `32` | JSON 上传请求体大小上限，单位 MiB。 |

## 图片上传与远程 NoneBot

从浏览器上传图片时，调试器会把图片保存到 `--resource-dir`，并在 OneBot 图片消息段的
`file` 和 `url` 字段中写入调试器的 HTTP 资源地址。

如果 NoneBot 运行在容器、虚拟机或另一台机器上，NoneBot 进程里的 `127.0.0.1` 可能不是
调试器所在地址。这时需要传入 NoneBot 能访问的地址：

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --self-id 10000 \
  --public-base-url http://host.docker.internal:8088
```

`--public-base-url` 只影响发送给 NoneBot 和插件的图片 URL。浏览器预览仍然使用当前打开
页面的调试器源地址。

如果要测试较大的 base64 图片上传：

```bash
onebot-v11-web-debugger \
  --connect ws://127.0.0.1:8080/onebot/v11/ws \
  --max-upload-mib 128
```

## 协议流程

1. 调试器连接到配置的反向 WebSocket 地址。
2. 调试器发送 OneBot v11 风格握手头：`X-Self-ID`、`X-Client-Role: Universal`，
   以及可选 bearer token。
3. 连接成功后，调试器发送一个最小 lifecycle connect 元事件。
4. 浏览器提交私聊或群聊消息。
5. 调试器构造数组格式消息段的 OneBot v11 消息事件。
6. NoneBot 通过 `nonebot-adapter-onebot.v11` 收到该事件。
7. 插件处理事件，并通过 OneBot v11 action 请求发送回复。
8. 调试器处理已支持 action，返回 OneBot 风格响应，并在页面中渲染交互。
9. 未支持 action 会收到失败响应，并保留在协议控制台中方便继续补 mock。

## 兼容性说明

调试器聚焦消息调试。生成的消息事件包含常见 OneBot v11 消息处理所需字段，包括
`time`、`self_id`、`post_type`、`message_type`、`sub_type`、`message_id`、
`user_id`、`message`、`raw_message`、`font` 和 `sender`。群聊事件还会包含
`group_id`。

`message` 字段使用数组格式消息段。`raw_message` 会从同一组消息段序列化为 CQ 码形式，
用于兼容部分读取原始消息的逻辑；但 CQ 码字符串解析不是当前主要输入路径。

机器人发出的消息会被标准化后渲染。文本和图片消息段会直接显示，未知消息段会以 JSON
形式展示，方便观察插件行为。

调试器不会模拟真实账号、好友列表、群列表、群成员、权限或平台状态。依赖额外 OneBot
API 的插件会在页面中显示未支持 action，直到为这些 API 增加 mock。

## 开发

安装开发依赖：

```bash
uv venv
uv pip install -e ".[dev]"
```

运行测试：

```bash
pytest
```

运行 lint：

```bash
ruff check .
```

构建发布包：

```bash
uv build
```

## 项目结构

```text
src/onebot_v11_web_debugger/
  cli.py       命令行入口。
  client.py    反向 WebSocket 客户端。
  config.py    运行时配置。
  protocol.py  OneBot v11 事件和 action 辅助函数。
  server.py    aiohttp 服务、上传处理和桥接编排。
  ui.py        内嵌浏览器 UI。
tests/         协议、服务端和反向 WebSocket 测试。
docs/          设计说明和项目规格文档。
```

## 后续方向

- 为更多 OneBot v11 API 增加可配置 mock。
- 支持 notice、request 和更多 meta event 模拟。
- 可选心跳事件。
- 命名调试用例和可重放会话。
- 多 bot/self ID 工作流。
- 时间线导入/导出。

## 许可证

MIT
