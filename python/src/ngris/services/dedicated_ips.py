from __future__ import annotations

from typing import Any

from ngris.services._base import AsyncBaseService, BaseService, acollect_pages, collect_pages, path_id


class DedicatedIPsService(BaseService):
    """Sync dedicated IPs service."""

    def list(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/dedicated-ips", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def list_requests(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/dedicated-ips/requests", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def create_request(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._post_raw("/dedicated-ips/requests", data)

    def cancel_request(self, request_uuid: str) -> None:
        self._client._post_void(f"/dedicated-ips/requests/{path_id(request_uuid, 'request_uuid')}/cancel", {})

    def release(self, assignment_uuid: str) -> None:
        """Release a dedicated IP: pass the assignment's ``uuid`` (an item of :meth:`list`)."""
        self._client._post_void(f"/dedicated-ips/{path_id(assignment_uuid, 'assignment_uuid')}/release", {})


class AsyncDedicatedIPsService(AsyncBaseService):
    """Async dedicated IPs service."""

    async def list(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/dedicated-ips", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def list_requests(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/dedicated-ips/requests", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def create_request(self, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._post_raw("/dedicated-ips/requests", data)

    async def cancel_request(self, request_uuid: str) -> None:
        await self._client._post_void(f"/dedicated-ips/requests/{path_id(request_uuid, 'request_uuid')}/cancel", {})

    async def release(self, assignment_uuid: str) -> None:
        await self._client._post_void(f"/dedicated-ips/{path_id(assignment_uuid, 'assignment_uuid')}/release", {})
