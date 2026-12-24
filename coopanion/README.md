# Coopanion 的 Bilibili 解析 World

此扩展适用于 Windows 上支持 Cortico World API 6 的 Coopanion。需要 Python 3.10+、Python Launcher（`py -3`）和网络。首次调用工具时会自动创建虚拟环境和安装依赖，启动桌宠时不会等待它们。

## 安装

从 [仓库 ZIP](https://github.com/LigeLoveRosita/astrbot_plugin_bili_resolver/archive/refs/heads/main.zip) 解压项目。在 Coopanion 的「World 扩展」中选择安装本地目录，指向含 `package.json` 的 `coopanion` 文件夹。安装后如果显示「待生效」，点击「重启进程」，在「我的 World」启用 Bilibili 解析。保留解压目录。

## 用法

- 对 Coo 说「解析 BV1qW411b7tz」。默认用本机 Pillow 生成卡片，工具会附上图片和保存路径。
- 对 Coo 说「搜 B 站的 Blender 入门教程」或「看看这个视频的热评」。
- 对 Coo 说「把这个 B 站视频转成 VRChat 播放链接」。只返回通过匿名读取检查的临时 MP4。链接过期后用原视频重新解析。
- 下载请明确提出。工具返回本机文件路径。
- 已在同一 Windows 用户下使用 lizi-bli 登录 B 站时，World 会复用登录状态。你也可以询问当前是否已登录。

Coo 能否直接展示或识别附件取决于客户端和当前模型。文字工具结果会保留卡片的本机路径。Coopanion World 与 DSH Desktop 的市场插件独立安装。
