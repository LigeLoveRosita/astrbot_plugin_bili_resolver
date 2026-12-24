"""Prepare the MCP runtime on first launch, then hand stdio to the server."""
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Bilibili Resolver requires Python 3.10 or later.")
    runtime = ROOT / ".venv"
    python = runtime / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    ready = runtime / ".bili-ready"
    if not python.is_file() or not ready.is_file():
        venv.EnvBuilder(with_pip=True).create(runtime)
        subprocess.run(
            [str(python), "-m", "pip", "install", "--disable-pip-version-check",
             "--no-cache-dir", "-r", str(ROOT / "requirements-bridge.txt")],
            stdin=subprocess.DEVNULL, stdout=sys.stderr, check=True,
        )
        ready.touch()
    return subprocess.call([str(python), str(ROOT / "bridge.py"), "mcp"])


if __name__ == "__main__":
    sys.exit(main())
