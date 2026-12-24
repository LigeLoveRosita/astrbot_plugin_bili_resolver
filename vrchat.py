"""Resolve public Bilibili video pages to a header-free MP4 URL."""
import asyncio
from urllib.parse import urlsplit

from aiohttp import ClientError

from .analysis_bilibili import b23_extract, extract, video_info
from .main import _extract_from_raw_message
from .video import fetch_play_url


async def resolve_vrchat(session, text):
    text = _extract_from_raw_message(text) or text
    # Only the Bilibili API and media hosts below receive requests.
    try:
        url, page, _ = extract(await b23_extract(text, session))
        if not url.startswith("https://api.bilibili.com/x/web-interface/view?"):
            return "请提供 B 站普通视频链接、短链或 BV/av 号。"
        info, _, _ = await video_info(url, session, page=page)
        if not info or not info.get("bvid") or not info.get("cid"):
            return "没有找到可用的视频分 P。"
        play = await fetch_play_url(session, info["bvid"], info["cid"], "480P")
    except (ClientError, asyncio.TimeoutError, RuntimeError, ValueError):
        return "暂时无法取得公开的单条 MP4 视频流。请检查链接、视频权限和网络后重试。"

    for candidate in dict.fromkeys([play["url"], *play["backup"]]):
        try:
            parsed = urlsplit(candidate)
            host = parsed.hostname or ""
            if (parsed.scheme != "https" or parsed.username or parsed.password
                    or parsed.port not in (None, 443)
                    or not any(host.endswith("." + suffix) for suffix in ("bilivideo.com", "bilivideo.cn", "bilivideo.net"))):
                continue
            async with session.get(candidate, headers={"Range": "bytes=0-31"},
                                   allow_redirects=False, timeout=5) as response:
                if response.status in (200, 206):
                    header = await response.content.readexactly(12)
                    if header[4:8] == b"ftyp":
                        return candidate
        except (ClientError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError):
            continue
    return "B 站没有提供可直接访问的 MP4。带登录权限、需要 Referer 或音视频分轨的地址无法直接复制到 VRChat。"
