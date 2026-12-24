"""Install a profile-owned DSH bundle without changing the application files."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
NAME = "dsh-plugin-bili-resolver"
START = "# >>> astrbot_plugin_bili_resolver"
END = "# <<< astrbot_plugin_bili_resolver"


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


def register(profile, root, python, remove=False):
    manifest = profile / "package.json"
    overlay = profile / "cordis.patch.yml"
    package = profile / "node_modules" / NAME
    source = root / "desktop-bundle"
    if not manifest.exists():
        raise SystemExit("请先运行一次 DSH Desktop，再从托盘退出。")
    doc = json.loads(manifest.read_text("utf-8-sig"))
    deps = doc.setdefault("dependencies", {})
    bundles = doc["dsh"]["profile"]["bundles"]
    if package.is_symlink() or (package.exists() and
            (not (package / ".bili-local").exists() or package.resolve() != package.absolute())):
        raise SystemExit("请先在客户端中卸载已有的市场版本。")
    if NAME in deps and not deps[NAME].startswith("file:"):
        raise SystemExit("请先卸载其他来源的同名插件。")
    changes = {}
    if overlay.exists():
        raw = overlay.read_bytes()
        start, end = START.encode(), END.encode()
        if start in raw or end in raw:
            if raw.count(start) != 1 or raw.count(end) != 1 or raw.index(start) >= raw.index(end):
                raise SystemExit("旧版配置标记异常，已停止。")
            changes[overlay] = raw.split(start)[0] + raw.split(end)[1].removeprefix(b"\r\n").removeprefix(b"\n")
            if not changes[overlay].strip():
                changes[overlay] = b"[]\n"
    if remove:
        deps.pop(NAME, None)
        if NAME in bundles:
            bundles.remove(NAME)
    else:
        if NAME not in bundles:
            bundles.append(NAME)
        deps[NAME] = "file:" + source.as_posix()
        temp = root / "temp"
        temp.mkdir(exist_ok=True)
        config = dict(serverName="bili", transport="stdio", command=str(python),
                      args=[str(root / "bridge.py"), "mcp"], cwd=str(root),
                      env={"TEMP": str(temp), "TMP": str(temp)})
        entry = dict(id="bili-resolver", name="@deepseek-ai/dsh-mcp-client", config=config)
        for folder in (source, package):
            folder.mkdir(parents=True, exist_ok=True)
            changes[folder / "package.json"] = (ROOT / "package.json").read_bytes()
            changes[folder / "logo.png"] = (ROOT / "logo.png").read_bytes()
            changes[folder / "cordis.patch.yml"] = ("- insert: " + json.dumps([entry]) + "\n").encode()
            changes[folder / ".bili-local"] = b"1"
    changes[manifest] = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode()
    originals = {p: p.read_bytes() if p.exists() else None for p in changes}
    try:
        for path, data in changes.items():
            if originals[path] == data:
                continue
            if path in (manifest, overlay) and originals[path] is not None:
                shutil.copy2(path, path.with_name(path.name + ".bak-" + str(time.time_ns())))
            write(path, data)
    except Exception:
        for path, old in originals.items():
            if old is None:
                path.unlink(missing_ok=True)
            else:
                write(path, old)
        raise
    if remove and package.exists():
        for filename in ("package.json", "logo.png", "cordis.patch.yml", ".bili-local"):
            (package / filename).unlink(missing_ok=True)


def choose():
    from tkinter import Tk, filedialog, messagebox
    window = Tk()
    window.withdraw()
    try:
        parent = filedialog.askdirectory(title="选择安装位置（会新建 BiliResolver 文件夹）",
                                         initialdir=str(ROOT.parent))
        if not parent:
            return None
        dest = Path(parent).resolve() / "BiliResolver"
        if dest == ROOT or ROOT in dest.parents:
            messagebox.showerror("安装位置", "请选择解压目录以外的位置。")
            return None
        if dest.exists():
            dest = dest.with_name("BiliResolver-" + time.strftime("%Y%m%d-%H%M%S"))
        if messagebox.askokcancel("确认安装", f"插件、虚拟环境和临时文件将保存到：\n{dest}\n\n请先完全退出 DSH Desktop。"):
            return dest
    finally:
        window.destroy()


def install(profile, dest):
    document = json.loads((profile / "package.json").read_text("utf-8-sig"))
    if "lizi-bli" in document.get("dependencies", {}) or "lizi-bli" in document["dsh"]["profile"]["bundles"]:
        raise SystemExit("已安装 npm 版 lizi-bli。请先在 DSH 中卸载，避免重复注册。")
    dest.mkdir()
    for name in ("__init__.py main.py analysis_bilibili.py auth.py bridge.py card.py "
                 "standalone.py video.py vrchat.py wbi.py test_bridge.py _conf_schema.json "
                 "requirements-bridge.txt desktop_setup.py Install-DSH-Desktop.cmd "
                 "logo.png package.json LICENSE BRIDGE.md").split():
        shutil.copy2(ROOT / name, dest / name)
    temp = dest / "temp"
    temp.mkdir()
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    def run(*args):
        subprocess.run(args, cwd=dest, env=env, check=True)
    run(sys.executable, "-m", "venv", ".venv")
    python = dest / ".venv/Scripts/python.exe"
    run(python, "-m", "pip", "install", "--no-cache-dir", "-r", "requirements-bridge.txt")
    run(python, "test_bridge.py")
    register(profile, dest, python)
    print("安装成功，请重新打开客户端，查看 插件 - 已安装。", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    profile = Path(os.getenv("DSH_HOME") or Path.home() / ".dsh") / "profiles/desktop"
    if args.remove:
        register(profile, ROOT, sys.executable, True)
        print("已取消注册，未删除安装目录。")
    elif (dest := choose()):
        install(profile, dest)

