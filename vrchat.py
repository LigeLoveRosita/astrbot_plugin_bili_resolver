"""Resolve public Bilibili video pages to a header-free MP4 URL."""
import asyncio
from urllib.parse import parse_qsl, urlsplit

from aiohttp import ClientError, ClientSession, ClientTimeout, DummyCookieJar

from .analysis_bilibili import b23_extract, extract, video_info
from .main import _extract_from_raw_message
from .video import fetch_play_url


async def resolve_vrchat(session, text, *, cookie=""):
    text = _extract_from_raw_message(text) or text
    # Only the Bilibili API and media hosts below receive requests.
    try:
        url, page, _ = extract(await b23_extract(text, session))
        if not url.startswith("https://api.bilibili.com/x/web-interface/view?"):
            return "请提供 B 站普通视频链接、短链或 BV/av 号。"
        info, _, _ = await video_info(url, session, page=page)
        if not info or not info.get("bvid") or not info.get("cid"):
            return "没有找到可用的视频分 P。"
    except (ClientError, asyncio.TimeoutError, RuntimeError, ValueError):
        return "暂时无法取得公开的单条 MP4 视频流。请检查链接、视频权限和网络后重试。"

    # The cookie goes only to the fixed Bilibili playurl API in fetch_play_url.
    cookie_fields = dict(field.strip().split("=", 1) for field in cookie.split(";") if "=" in field)
    cookie_values = {value for value in cookie_fields.values() if value}
    async with ClientSession(cookie_jar=DummyCookieJar(), timeout=ClientTimeout(total=5)) as viewer:
        for credentials in (cookie, "") if cookie else ("",):
            try:
                play = await fetch_play_url(session, info["bvid"], info["cid"], "480P", cookie=credentials)
            except (ClientError, asyncio.TimeoutError, RuntimeError, ValueError):
                continue
            link = await _anonymous_mp4(viewer, play, cookie_values)
            if link:
                return link
    return "未找到无需登录即可读取的 MP4。该视频可能需要网页来源、登录权限，或只提供分轨视频。"


async def _anonymous_mp4(session, play, cookie_values):
    for candidate in dict.fromkeys([play["url"], *play["backup"]]):
        try:
            parsed = urlsplit(candidate)
            host = parsed.hostname or ""
            if (parsed.scheme != "https" or parsed.username or parsed.password
                    or parsed.port not in (None, 443)
                    or not any(host.endswith("." + suffix) for suffix in ("bilivideo.com", "bilivideo.cn", "bilivideo.net"))):
                continue
            credentials = {"sessdata", "bili_jct", "dedeuserid", "dedeuserid__ckmd5", "sid", "cookie", "access_key"}
            if any(key.lower() in credentials or value in cookie_values
                   for key, value in parse_qsl(parsed.query)):
                continue
            async with session.get(candidate, headers={"Range": "bytes=0-31"},
                                   allow_redirects=False) as response:
                if response.status == 206:
                    header = await response.content.readexactly(12)
                    if header[4:8] == b"ftyp":
                        return candidate
        except (ClientError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError):
            continue
    return None
