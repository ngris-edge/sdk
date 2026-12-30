from __future__ import annotations

from typing import Any

from ngris.services._base import AsyncBaseService, BaseService, acollect_pages, collect_pages


class DomainsService(BaseService):
    """Sync domains service."""

    def list_available(self) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                "/domains/available", params={"page": page, "page_size": page_size}
            ).json(),
            "items",
        )

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        """Add a domain (``POST /domains/self``).

        The API answers ``202 Accepted`` with ``{"ok": true, "uuid": ...,
        "status": ..., "provisioning_mode": ..., "message": ...}`` (plus
        optional ``cert_method``, ``cname_target``, ``required_records``).

        With a DNS login the answer can take up to 50 seconds. Create the
        client with ``read_timeout=60`` for it. After a time-out look at your
        domains first, and try again if it isn't there.
        """
        return self._client._post_raw("/domains/self", data)

    def update(self, uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update a domain. The API answers ``{"ok": true}``, not the domain.

        With a new DNS login the answer can take up to 50 seconds. Create the
        client with ``read_timeout=60`` for it. After a time-out look at the
        domain first, then try again.
        """
        return self._client._put_raw(f"/domains/self/{uuid}", data)

    def delete(self, uuid: str) -> None:
        self._client._delete_void(f"/domains/self/{uuid}")

    def get_acme_status(self, uuid: str) -> dict[str, Any]:
        resp = self._client._get(f"/domains/self/{uuid}/acme/status")
        return resp.json()

    def reissue_ssl(self, uuid: str) -> dict[str, Any]:
        return self._client._post_raw(f"/domains/self/{uuid}/reissue-ssl", {})

    def list_dns_records(self, uuid: str) -> list[dict[str, Any]]:
        return collect_pages(
            lambda page, page_size: self._client._get(
                f"/domains/self/{uuid}/dns-records", params={"page": page, "page_size": page_size}
            ).json(),
            "records",
        )

    def create_dns_record(self, uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._post_raw(f"/domains/self/{uuid}/dns-records", data)

    def update_dns_record(self, uuid: str, record_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._put_raw(f"/domains/self/{uuid}/dns-records/{record_id}", data)

    def delete_dns_record(self, uuid: str, record_id: str) -> None:
        """Delete one DNS record.

        Raises ``NotFoundError`` when the record isn't there. It may be gone
        already, or, at Route 53, Namecheap, cPanel and Virtualmin, it has
        changed since you listed it and is still in the zone: list the records
        again to see.
        The other ``delete`` methods treat a 404 as success.
        """
        self._client._delete(f"/domains/self/{uuid}/dns-records/{record_id}")


class AsyncDomainsService(AsyncBaseService):
    """Async domains service."""

    async def list_available(self) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get("/domains/available", params={"page": page, "page_size": page_size})
            return resp.json()

        return await acollect_pages(_fetch, "items")

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        """Add a domain (``POST /domains/self``).

        The API answers ``202 Accepted`` with ``{"ok": true, "uuid": ...,
        "status": ..., "provisioning_mode": ..., "message": ...}`` (plus
        optional ``cert_method``, ``cname_target``, ``required_records``).

        With a DNS login the answer can take up to 50 seconds. Create the
        client with ``read_timeout=60`` for it. After a time-out look at your
        domains first, and try again if it isn't there.
        """
        return await self._client._post_raw("/domains/self", data)

    async def update(self, uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        """Update a domain. The API answers ``{"ok": true}``, not the domain.

        With a new DNS login the answer can take up to 50 seconds. Create the
        client with ``read_timeout=60`` for it. After a time-out look at the
        domain first, then try again.
        """
        return await self._client._put_raw(f"/domains/self/{uuid}", data)

    async def delete(self, uuid: str) -> None:
        await self._client._delete_void(f"/domains/self/{uuid}")

    async def get_acme_status(self, uuid: str) -> dict[str, Any]:
        resp = await self._client._get(f"/domains/self/{uuid}/acme/status")
        return resp.json()

    async def reissue_ssl(self, uuid: str) -> dict[str, Any]:
        return await self._client._post_raw(f"/domains/self/{uuid}/reissue-ssl", {})

    async def list_dns_records(self, uuid: str) -> list[dict[str, Any]]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get(
                f"/domains/self/{uuid}/dns-records", params={"page": page, "page_size": page_size}
            )
            return resp.json()

        return await acollect_pages(_fetch, "records")

    async def create_dns_record(self, uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._post_raw(f"/domains/self/{uuid}/dns-records", data)

    async def update_dns_record(self, uuid: str, record_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._put_raw(f"/domains/self/{uuid}/dns-records/{record_id}", data)

    async def delete_dns_record(self, uuid: str, record_id: str) -> None:
        """Delete one DNS record.

        Raises ``NotFoundError`` when the record isn't there. It may be gone
        already, or, at Route 53, Namecheap, cPanel and Virtualmin, it has
        changed since you listed it and is still in the zone: list the records
        again to see.
        The other ``delete`` methods treat a 404 as success.
        """
        await self._client._delete(f"/domains/self/{uuid}/dns-records/{record_id}")
