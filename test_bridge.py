import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import aiohttp
from aiohttp import web
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import bridge

BV = "BV1GJ411x7h7"


class BridgeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, BILI_DATA_DIR=folder.name, BILI_CONFIG="")
        env.start()
        self.addCleanup(env.stop)
        self.plugin = bridge.BilibiliAnalysis(None, {})
        self.addAsyncCleanup(self.plugin.terminate)

    async def test_stdio(self):
        params = StdioServerParameters(command=sys.executable,
            args=[str(bridge.ROOT / "bridge.py"), "mcp"],
            env={k: os.environ[k] for k in ("BILI_DATA_DIR", "PYTHONPATH", "PATH") if k in os.environ})
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = await client.list_tools()
            self.assertEqual({t.name for t in tools.tools}, {
                "bili_resolve", "bili_search", "bili_download", "bili_comments", "bili_status", "bili_vrchat_url"})
            result = await client.call_tool("bili_comments", {"text": "invalid"})
            self.assertFalse(result.isError)
            self.assertIn("用法", result.content[0].text)
            result = await client.call_tool("bili_status")
            self.assertFalse(result.isError)
            self.assertIn("没有保存 B 站登录状态", result.content[0].text)

    async def test_access(self):
        call = AsyncMock()
        payload = dict(post_type="message", message_type="private", user_id=12,
                       self_id=42, message="/b站退出")
        await bridge.handle(self.plugin, payload, call, set())
        await bridge.handle(self.plugin, dict(payload, message_type="group", group_id=7), call, {"12"})
        await bridge.handle(self.plugin, dict(payload, user_id=42), call, {"42"})
        call.assert_not_awaited()
        await bridge.handle(self.plugin, payload, call, {"12"})
        call.assert_awaited_once()

    async def test_group_filter_and_commands(self):
        call = AsyncMock()
        msg = dict(post_type="message", message_type="group", group_id=7,
                   user_id=12, self_id=42, message="/搜视频")
        self.plugin.group_list = ["7"]
        await bridge.handle(self.plugin, msg, call, set())
        call.assert_not_awaited()
        self.plugin.group_whitelist_mode = True
        for cmd in ("/搜视频", "/看评论", "/取视频"):
            await bridge.handle(self.plugin, dict(msg, message=cmd), call, set())
        self.assertEqual(call.await_count, 3)

    async def test_video_is_separate(self):
        info = dict(cid=1, bvid=BV, title="视频", duration_sec=3)
        path = Path(os.environ["BILI_DATA_DIR"]) / "clip.mp4"
        path.write_bytes(b"abc")
        call = AsyncMock()
        msg = dict(post_type="message", message_type="private", user_id=12,
                   self_id=42, message="/下视频 " + BV)
        with patch("_bili_standalone.main.video_info", return_value=(info, BV, None)), \
                patch("_bili_standalone.main.bili_video.prepare", return_value={"path": str(path), "size": 3}):
            await bridge.handle(self.plugin, msg, call, set())
        self.assertEqual([[x["type"] for x in c.args[1]["message"]]
                          for c in call.await_args_list], [["text"], ["video"]])

    async def test_media(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.mp4"
            path.write_bytes(b"abc")
            chain = bridge.encode_media([{"type": "video", "data": {"file": str(path)}}])
            self.assertEqual(chain[0]["data"]["file"], "base64://YWJj")

    async def test_websocket(self):
        received = []
        async def endpoint(request):
            ws = web.WebSocketResponse()
            await ws.prepare(request)
            for kind, msg in [
                ("group", [{"type": "json", "data": {"data": json.dumps({
                    "meta": {"detail_1": {"qqdocurl": "https://www.bilibili.com/video/" + BV}}
                })}}]),
                ("private", [{"type": "text", "data": {"text": BV}}]),
            ]:
                await ws.send_json(dict(post_type="message", message_type=kind, message=msg,
                                        group_id=7, user_id=12, self_id=42))
                data = await ws.receive_json(timeout=8)
                received.append(data)
                await ws.send_json(dict(retcode=0, echo=data["echo"]))
            await ws.close()
            return ws

        app = web.Application()
        app.router.add_get("/", endpoint)
        runner = web.AppRunner(app)
        await runner.setup()
        self.addAsyncCleanup(runner.cleanup)
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        url = "ws://127.0.0.1:%d/" % runner.addresses[0][1]
        info = dict(aid=1, bvid=BV, text_vurl=BV, title="测试视频", owner=dict(mid=1))
        with patch("_bili_standalone.main.video_info", return_value=(info, BV, None)), \
                patch("_bili_standalone.main.fetch_comments", return_value=([], 0)):
            async with aiohttp.ClientSession() as client, client.ws_connect(url) as ws:
                await bridge.listen(ws, self.plugin, set())
        self.assertEqual([r["action"] for r in received], ["send_group_msg", "send_private_msg"])
        for r in received:
            self.assertTrue(r["params"]["message"][0]["data"]["file"].startswith("base64://iVBOR"))


if __name__ == "__main__":
    unittest.main()
