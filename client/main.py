from __future__ import annotations

import asyncio
import sys

from PyQt5.QtWidgets import QApplication
from qasync import QEventLoop

from config import APP_VERSION, ClientConfig, resolve_endpoints
from gui import BazaXWindow
from modules import stealth
from transport import Transport


def main() -> int:
    stealth.set_dpi_awareness()
    if "--silent" in sys.argv:
        stealth.hide_console()
    if not stealth.single_instance():
        return 0

    cfg = ClientConfig().load()

    app = QApplication(sys.argv)
    app.setApplicationName("BazaX")
    app.setQuitOnLastWindowClosed(False)

    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    transport = Transport(cfg)

    def submit(script: str) -> None:
        asyncio.ensure_future(transport._send({"type": "log", "kind": "script", "message": "execute"}))
        asyncio.ensure_future(transport._run_task({"task_id": "local", "kind": "script", "payload": {"script": script}}))

    window = BazaXWindow(submit)
    transport.on_status = window.push_status
    transport.on_log = window.push_log
    window.bind_meta(stealth.hwid(), cfg.server_url)

    if cfg.autostart:
        stealth.install_autostart()

    window.push_log(f"BazaX v{APP_VERSION} bootstrap")
    if not cfg.silent_start:
        window.show()

    with loop:
        loop.create_task(transport.run())
        loop.run_forever()

    return 0


if __name__ == "__main__":
    sys.exit(main())
