from __future__ import annotations

from typing import Any

from ngris.models.client_cas import ClientCA, MTLSConfig
from ngris.services._base import AsyncBaseService, BaseService, acollect_pages, collect_pages, path_id


class ClientCAsService(BaseService):
    """Sync client CAs service."""

    def list(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/client-cas", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def create(self, data: dict[str, Any]) -> ClientCA:
        return self._client._post_json("/client-cas", data, ClientCA)

    def get(self, ca_uuid: str) -> ClientCA:
        return self._client._get_json(f"/client-cas/{path_id(ca_uuid, 'ca_uuid')}", ClientCA)

    def delete(self, ca_uuid: str) -> None:
        self._client._delete_void(f"/client-cas/{path_id(ca_uuid, 'ca_uuid')}")

    def get_mtls(self, endpoint_uuid: str) -> MTLSConfig:
        return self._client._get_json(f"/endpoints/{endpoint_uuid}/mtls", MTLSConfig)

    def update_mtls(self, endpoint_uuid: str, data: dict[str, Any]) -> None:
        self._client._put_void(f"/endpoints/{endpoint_uuid}/mtls", data)


class AsyncClientCAsService(AsyncBaseService):
    """Async client CAs service."""

    async def list(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/client-cas", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def create(self, data: dict[str, Any]) -> ClientCA:
        return await self._client._post_json("/client-cas", data, ClientCA)

    async def get(self, ca_uuid: str) -> ClientCA:
        return await self._client._get_json(f"/client-cas/{path_id(ca_uuid, 'ca_uuid')}", ClientCA)

    async def delete(self, ca_uuid: str) -> None:
        await self._client._delete_void(f"/client-cas/{path_id(ca_uuid, 'ca_uuid')}")

    async def get_mtls(self, endpoint_uuid: str) -> MTLSConfig:
        return await self._client._get_json(f"/endpoints/{endpoint_uuid}/mtls", MTLSConfig)

    async def update_mtls(self, endpoint_uuid: str, data: dict[str, Any]) -> None:
        await self._client._put_void(f"/endpoints/{endpoint_uuid}/mtls", data)
