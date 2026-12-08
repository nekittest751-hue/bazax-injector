from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket
from loguru import logger


@dataclass
class AgentConnection:
    agent_id: str
    ws: WebSocket
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    async def send(self, data: dict[str, Any]) -> bool:
        async with self.send_lock:
            try:
                await self.ws.send_json(data)
                return True
            except Exception:
                logger.warning("agent {} send failed", self.agent_id)
                return False


class ConnectionManager:
    def __init__(self) -> None:
        self._agents: dict[str, AgentConnection] = {}
        self._panels: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def register_agent(self, agent_id: str, ws: WebSocket) -> AgentConnection:
        conn = AgentConnection(agent_id=agent_id, ws=ws)
        async with self._lock:
            old = self._agents.get(agent_id)
            self._agents[agent_id] = conn
        if old is not None:
            try:
                await old.ws.close(code=4000)
            except Exception:
                pass
        logger.info("agent online: {}", agent_id)
        return conn

    async def unregister_agent(self, agent_id: str, ws: WebSocket) -> bool:
        async with self._lock:
            current = self._agents.get(agent_id)
            if current is None or current.ws is not ws:
                return False
            self._agents.pop(agent_id, None)
        logger.info("agent offline: {}", agent_id)
        return True

    async def send_to_agent(self, agent_id: str, data: dict[str, Any]) -> bool:
        conn = self._agents.get(agent_id)
        if conn is None:
            return False
        return await conn.send(data)

    def is_online(self, agent_id: str) -> bool:
        return agent_id in self._agents

    @property
    def online_ids(self) -> list[str]:
        return list(self._agents.keys())

    async def register_panel(self, ws: WebSocket) -> None:
        async with self._lock:
            self._panels.add(ws)
        logger.info("panel online ({} total)", len(self._panels))

    async def unregister_panel(self, ws: WebSocket) -> None:
        async with self._lock:
            self._panels.discard(ws)
        logger.info("panel offline ({} left)", len(self._panels))

    async def broadcast_panels(self, data: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._panels)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._panels.discard(ws)


manager = ConnectionManager()
