from __future__ import annotations

from typing import Any

from ngris.models.tunnels import Tunnel
from ngris.services._base import AsyncBaseService, BaseService, acollect_pages, collect_pages, path_id


class TunnelsService(BaseService):
    """Sync tunnels service."""

    def list(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/tunnels", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def get(self, tunnel_uuid: str) -> Tunnel:
        return self._client._get_json(f"/tunnels/{path_id(tunnel_uuid, 'tunnel_uuid')}", Tunnel)


class AsyncTunnelsService(AsyncBaseService):
    """Async tunnels service."""

    async def list(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/tunnels", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def get(self, tunnel_uuid: str) -> Tunnel:
        return await self._client._get_json(f"/tunnels/{path_id(tunnel_uuid, 'tunnel_uuid')}", Tunnel)
