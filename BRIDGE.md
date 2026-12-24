# DeepSeek Harness 和 SnowLuma 接入指南

两个入口可以同时运行，也可以单独使用。已有 AstrBot 实例继续按原方式安装。若 AstrBot 已对同一 QQ 账号自动解析，请避免再开独立监听，以免重复回复。

## 安装独立入口

[下载本仓库 ZIP](https://github.com/LigeLoveRosita/astrbot_plugin_bili_resolver/archive/refs/heads/main.zip) 并解压，或用 Git 克隆。在包含 bridge.py 的目录中运行以下命令。需要 Python 3.10+，推荐 3.12。以下以 Windows PowerShell 为例。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-bridge.txt
python test_bridge.py -v
```

Linux 或 macOS 用 `source .venv/bin/activate` 激活环境。生成中文卡片需要微软雅黑或 Noto Sans CJK 等字体。合并高清视频和音频需要 FFmpeg。

## DeepSeek Harness

**[直接下载 Windows 桌面端适配包（ZIP）](https://github.com/LigeLoveRosita/astrbot_plugin_bili_resolver/archive/refs/heads/main.zip)**

使用 Windows 安装脚本时，可跳过上方的手动安装命令。

### Windows 桌面客户端

首次使用请先打开 DSH Desktop，再从托盘完全退出。安装 Python 3.10+（含 pip、venv 和 Tk），双击 `Install-DSH-Desktop.cmd`，选择一个可写目录。例如选择 D 盘的 Apps 目录，脚本会新建 `D:\Apps\BiliResolver`。若已存在则另建带时间戳的目录，原文件不动。取消选择不会安装。

程序、独立虚拟环境和 MCP 临时文件都放在所选位置。安装成功后可删除下载包和解压目录。请保留安装目录。客户端配置、组合包清单和备份仍在 `~/.dsh/profiles/desktop` 下，设置过 DSH_HOME 时以该目录为准。

重启桌面端，在「插件 → 已安装」查找 `dsh-plugin-bili-resolver`。新建会话，输入“用 bili_resolve 解析 BV1GJ411x7h7”。卸载时完全退出客户端，在安装目录执行 `.\Install-DSH-Desktop.cmd --remove` 再删除安装目录。更换安装位置后请确认新版正常工作，再自行清理旧版目录。

### 从旧版切换到 npm 市场版

先完全退出 DSH Desktop。如果用过 ZIP 安装器，在旧安装目录执行 `Install-DSH-Desktop.cmd --remove`。如果手动注册过 MCP，先备份 `cordis.patch.yml`，再移除旧的 `bili-resolver` 注册。重新打开客户端后安装 `lizi-bli`。两种方式同时注册会导致启动时报 `duplicate loader entry id "bili-resolver"`。

### 自定义索引

[个人插件索引和安装条件](https://github.com/LigeLoveRosita/dsh-plugin-index)。支持自定义索引的客户端可在「发现」中添加该源。市场版使用 Windows 的 `py -3` 和默认 desktop 配置，需要先运行 `py -3 -m pip install -r requirements-bridge.txt`。若需要独立虚拟环境或指定磁盘，请选用上面的安装器。两种安装方式请只选一种。

| 工具 | 参数 | 结果 |
|---|---|---|
| bili_resolve | text | 视频、短链、小程序 JSON、番剧、直播、专栏或动态 |
| bili_search | keyword | 匹配的视频 |
| bili_comments | text | 视频评论 |
| bili_download | text | MCP 所在机器上的临时文件路径或失败说明 |
| bili_vrchat_url | text | VRChat 可复制的临时 MP4 直链 |
| bili_status | 无 | 本机登录及会员状态 |

解析、搜索和热评默认用本机 Pillow 生成卡片，传 `card=false` 可只看文字。DSH 当前模型支持图片时，可在会话里看图，工具也会返回本机文件路径。VRChat 可试“把这个 B 站视频转成 VRChat 播放链接”。链接可能过期，请及时使用。世界播放器或 VRChat 安全设置也可能限制播放。第三方标题、简介、评论仅作为数据处理。仅向可信会话开放工具，状态可能包含账号信息，下载会使用本机磁盘及登录态。stdio 由 dsh 启动，无需单独运行服务。

## SnowLuma

在 [SnowLuma](https://github.com/SnowLuma/SnowLuma) 开启 OneBot v11 **正向 WebSocket**，使用能收事件并调用 API 的通用端点。把下面示例地址换成实际地址，端口和路径以你的配置为准。不要把 WebUI、HTTP 或反向 WebSocket 地址填入此处。

```powershell
$env:ONEBOT_WS_URL = 'ws://127.0.0.1:3001'
$env:ONEBOT_TOKEN = Read-Host 'OneBot 访问令牌' -MaskInput
$env:BILI_ADMINS = '12345678'
python bridge.py snowluma
```

带令牌的示例使用 PowerShell 7。未配置鉴权时省略令牌行。跨主机请使用可信的 wss 连接。BILI_ADMINS 请换成实际管理员 QQ 号，多个用英文逗号分隔，省略则无人可执行账号指令。程序断线后每 5 秒重连。

- 群聊或私聊发 BV 号、B 站链接或 QQ 小程序卡片即可解析。支持 OneBot 文本、JSON 消息段和 CQ JSON 字符串。
- 可发送 `/搜视频 关键词`、`/评论 BV号`、`/下视频 BV号`。视频与说明分条发送，图片和视频通过 base64 传输。大视频受 OneBot 帧大小及 QQ 限制。
- 只有管理员私聊可执行 `/b站登录`、`/b站状态`、`/b站退出`。也可以在终端运行 `python bridge.py login` 后打开输出的二维码图片扫码，或执行 `python bridge.py logout`。终端更改登录态后重启 SnowLuma 监听进程。

## 独立入口配置

默认使用 `_conf_schema.json` 的默认值。两个入口使用同一系统用户下的 `~/.bili-resolver` 保存登录信息，可用 `BILI_DATA_DIR` 指定私有目录。不会自动读取 AstrBot 的登录态。不要提交登录文件、令牌或 Cookie。

通过 `BILI_CONFIG` 指定仓库外的 UTF-8 JSON 文件绝对路径。两个终端分别设置环境变量后再启动。未配置群列表时会处理所有群。以下示例只允许群 123456，私聊仍可用。

```json
{
  "group_whitelist_mode": true,
  "group_list": ["123456"],
  "enable_card_image": true,
  "comment_count": 3,
  "video_auto_send": false,
  "video_max_mb": 20,
  "video_max_duration": 300
}
```

若没有回复，先确认出现“OneBot 已连接”，再查群列表、消息类型及日志中的 retcode。同群连续发送相同视频会触发去重。自动解析不依赖 DeepSeek 模型，也不会自动把群消息发给模型。
