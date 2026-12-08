from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

APP_NAME = "BazaX"
APP_VERSION = "1.0.0"

DEFAULT_SERVER = "ws://127.0.0.1:8000"
DEFAULT_HTTP = "http://127.0.0.1:8000"


def _base_dir() -> Path:
    root = os.environ.get("APPDATA") or str(Path.home())
    path = Path(root) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


CONFIG_PATH = _base_dir() / "config.json"


class ClientConfig:
    def __init__(self) -> None:
        self.server_url: str = DEFAULT_SERVER
        self.http_url: str = DEFAULT_HTTP
        self.agent_key: str = ""
        self.autostart: bool = True
        self.silent_start: bool = False
        self.heartbeat_interval: int = 25
        self.reconnect_max: int = 60

    def load(self) -> "ClientConfig":
        if CONFIG_PATH.exists():
            try:
                data = json.loads(CONFIG_PATH.read_text("utf-8"))
            except Exception:
                data = {}
            for key, value in data.items():
                if hasattr(self, key):
                    setattr(self, key, value)
        return self

    def save(self) -> None:
        payload: dict[str, Any] = {
            "server_url": self.server_url,
            "http_url": self.http_url,
            "agent_key": self.agent_key,
            "autostart": self.autostart,
            "silent_start": self.silent_start,
            "heartbeat_interval": self.heartbeat_interval,
            "reconnect_max": self.reconnect_max,
        }
        try:
            CONFIG_PATH.write_text(json.dumps(payload, indent=2), "utf-8")
        except Exception:
            pass

    def ws_url(self) -> str:
        url = self.server_url.rstrip("/") + "/ws/agent"
        if self.agent_key:
            url += f"?agent_key={self.agent_key}"
        return url

    def http(self, path: str) -> str:
        return self.http_url.rstrip("/") + path


def resolve_endpoints(server: str) -> tuple[str, str]:
    raw = server.strip().rstrip("/")
    if raw.startswith("wss://"):
        return raw, "https://" + raw[len("wss://") :]
    if raw.startswith("ws://"):
        return raw, "http://" + raw[len("ws://") :]
    if raw.startswith("https://"):
        return "wss://" + raw[len("https://") :], raw
    if raw.startswith("http://"):
        return "ws://" + raw[len("http://") :], raw
    return "ws://" + raw, "http://" + raw
