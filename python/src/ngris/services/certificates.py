from __future__ import annotations

from typing import Any

from ngris.services._base import AsyncBaseService, BaseService, acollect_pages, collect_pages


class CertificatesService(BaseService):
    """Sync certificates service."""

    def list(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/certificates/self", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def upload(self, data: dict[str, Any]) -> dict[str, Any]:
        """Upload a custom TLS certificate (``POST /certificates/self``).

        The API returns ``{"ok": true, "domain_uuid": ..., "domain_status": ...}``.
        """
        return self._client._post_raw("/certificates/self", data)

    def delete(self, uuid: str) -> None:
        self._client._delete_void(f"/certificates/self/{uuid}")

    def download(self, uuid: str) -> bytes:
        resp = self._client._get(f"/certificates/self/{uuid}/download")
        return resp.content


class AsyncCertificatesService(AsyncBaseService):
    """Async certificates service."""

    async def list(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/certificates/self", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def upload(self, data: dict[str, Any]) -> dict[str, Any]:
        """Upload a custom TLS certificate (``POST /certificates/self``).

        The API returns ``{"ok": true, "domain_uuid": ..., "domain_status": ...}``.
        """
        return await self._client._post_raw("/certificates/self", data)

    async def delete(self, uuid: str) -> None:
        await self._client._delete_void(f"/certificates/self/{uuid}")

    async def download(self, uuid: str) -> bytes:
        resp = await self._client._get(f"/certificates/self/{uuid}/download")
        return resp.content
