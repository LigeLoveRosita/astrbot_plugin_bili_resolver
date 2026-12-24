"""Register the local MCP process only in the DSH Desktop profile."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
START = "# >>> astrbot_plugin_bili_resolver"
END = "# <<< astrbot_plugin_bili_resolver"


def update(path, remove=False):
    if not path.parent.is_dir():
        raise SystemExit("请先启动一次 DSH Desktop 并退出，未找到 " + str(path.parent))
    original = path.read_bytes() if path.exists() else b""
    text = original.decode("utf-8-sig")
    nl = "\r\n" if "\r\n" in text else "\n"
    if START in text or END in text:
        if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
            raise SystemExit("配置标记不完整，保留原文件")
        before, rest = text.split(START)
        text = before + rest.split(END)[1].removeprefix(nl)
    elif remove:
        return
    if not remove:
        if re.search(r"""(?m)^\s*(?:-\s*)?(?:id:\s*['"]?bili-resolver|serverName:\s*['"]?bili)['"]?\s*(?:#.*)?$""", text):
            raise SystemExit("已存在同名 MCP 配置，未覆盖")
        if text.strip() == "[]":
            text = ""
        content = re.sub(r"(?m)^\s*#.*$", "", text).strip()
        if content and not content.startswith("- "):
            raise SystemExit("无法识别配置")
        config = dict(serverName="bili", transport="stdio", command=sys.executable,
                      args=[str(ROOT / "bridge.py"), "mcp"], cwd=str(ROOT))
        entry = dict(id="bili-resolver", name="@deepseek-ai/dsh-mcp-client", config=config)
        block = "- insert: " + json.dumps([entry], ensure_ascii=False)
        if text and not text.endswith("\n"):
            text += nl
        text += nl.join((START, block, END, ""))
    if not text.strip():
        text = "[]" + nl
    data = text.encode("utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8")
    if data == original:
        return
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak-" + str(time.time_ns())))
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
    os.replace(out.name, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    home = Path(os.getenv("DSH_HOME") or Path.home() / ".dsh")
    update(home / "profiles" / "desktop" / "cordis.patch.yml", args.remove)
    print("桌面端配置已更新，请重新打开 DeepSeek Harness。")
