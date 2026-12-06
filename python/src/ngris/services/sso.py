from __future__ import annotations

from typing import Any

from ngris.models.sso import SSOConfig
from ngris.services._base import AsyncBaseService, BaseService, path_id


class SSOService(BaseService):
    """Sync SSO service."""

    def _signin(self) -> str:
        return self._client._config.signin_base_url

    def list(self) -> list[dict[str, Any]]:
        resp = self._client._get("/sso/config", base_url=self._signin())
        return resp.json()

    def create(self, data: dict[str, Any]) -> SSOConfig:
        return self._client._post_json("/sso/config", data, SSOConfig, base_url=self._signin())

    def get(self, config_uuid: str) -> SSOConfig:
        return self._client._get_json(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}", SSOConfig, base_url=self._signin()
        )

    def update(self, config_uuid: str, data: dict[str, Any]) -> SSOConfig:
        return self._client._put_json(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}", data, SSOConfig, base_url=self._signin()
        )

    def delete(self, config_uuid: str) -> None:
        self._client._delete_void(f"/sso/config/{path_id(config_uuid, 'config_uuid')}", base_url=self._signin())

    def test(self, config_uuid: str) -> dict[str, Any]:
        return self._client._post_raw(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}/test", {}, base_url=self._signin()
        )


class AsyncSSOService(AsyncBaseService):
    """Async SSO service."""

    def _signin(self) -> str:
        return self._client._config.signin_base_url

    async def list(self) -> list[dict[str, Any]]:
        resp = await self._client._get("/sso/config", base_url=self._signin())
        return resp.json()

    async def create(self, data: dict[str, Any]) -> SSOConfig:
        return await self._client._post_json("/sso/config", data, SSOConfig, base_url=self._signin())

    async def get(self, config_uuid: str) -> SSOConfig:
        return await self._client._get_json(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}", SSOConfig, base_url=self._signin()
        )

    async def update(self, config_uuid: str, data: dict[str, Any]) -> SSOConfig:
        return await self._client._put_json(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}", data, SSOConfig, base_url=self._signin()
        )

    async def delete(self, config_uuid: str) -> None:
        await self._client._delete_void(f"/sso/config/{path_id(config_uuid, 'config_uuid')}", base_url=self._signin())

    async def test(self, config_uuid: str) -> dict[str, Any]:
        return await self._client._post_raw(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}/test", {}, base_url=self._signin()
        )
