from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
ENTRY = ROOT / "main.py"

ARGS = [
    sys.executable, "-m", "nuitka", "--onefile",
    "--windows-console-mode=disable", "--enable-plugin=pyqt5",
    "--windows-icon-from-ico=icon.ico", "--assume-yes-for-downloads",
    "--company-name=BazaX", "--product-name=BazaX",
    "--file-version=1.0.0.0", "--product-version=1.0.0.0",
    "--output-dir=dist", "--include-package=qasync",
    "--include-package=websockets", "--include-package=cryptography",
    "--include-package=psutil", "--include-package=loguru",
    str(ENTRY),
]


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST, ignore_errors=True)
    args = list(ARGS)
    if not (ROOT / "icon.ico").exists():
        args = [a for a in args if not a.startswith("--windows-icon-from-ico")]
    print(" ".join(args))
    return subprocess.call(args, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
