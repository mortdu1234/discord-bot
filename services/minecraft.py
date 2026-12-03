"""Ping d'un serveur Minecraft Java via mcstatus (en passant par MC-router)."""
import logging
from dataclasses import dataclass

from mcstatus import JavaServer

import config
from services.pterodactyl import address_from_attributes

log = logging.getLogger(__name__)

# Clés en minuscules : la casse du nom dans le panel n'a pas d'importance
_HOSTS = {k.lower(): v for k, v in config.MC_HOSTNAMES.items()}


def address_for(attr: dict) -> tuple[str, int] | None:
    """Adresse à pinger : le hostname MC-router si connu, sinon l'allocation Pterodactyl."""
    host = _HOSTS.get(attr["name"].lower())
    return (host, config.MC_ROUTER_PORT) if host else address_from_attributes(attr)


@dataclass
class McStatus:
    online: int
    max: int
    players: list[str]
    latency: float  # ms

    @property
    def player_count(self) -> str:
        return f"{self.online}/{self.max}"


async def ping(host: str, port: int, timeout: float = 3) -> McStatus | None:
    """Un seul appel réseau pour récupérer joueurs + latence. None en cas d'échec."""
    try:
        server = JavaServer(host, port, timeout=timeout)
        status = await server.async_status()
    except Exception as e:
        log.warning("Ping Minecraft échoué pour %s:%s → %s", host, port, e)
        return None

    sample = status.players.sample or []
    return McStatus(
        online=status.players.online,
        max=status.players.max,
        players=[p.name for p in sample],
        latency=round(status.latency, 1),
    )