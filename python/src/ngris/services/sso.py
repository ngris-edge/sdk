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
        """Create an account SSO configuration (``POST /sso/config``).

        Supports ``provider_type`` values ``google``, ``github``, ``oidc``, and
        ``saml`` (optional ``email_attribute``; SAML configs carry no
        ``client_id``/``client_secret`` and return ngris SP values in
        ``saml``). Every provider type waits for DNS domain verification
        (:meth:`verify_domain`) before applying or being enforced. Creating
        ``google``/``github`` configs, passing SAML IdP metadata
        (``metadata_url``/``metadata_xml``), changing a verified provider, or
        deleting a verified config requires an interactive dashboard session
        (API keys receive ``403 interactive_session_required``).
        """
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

    def verify_domain(self, config_uuid: str) -> dict[str, Any]:
        """Verify the email domain's DNS TXT record (``POST /sso/config/{uuid}/verify-domain``)."""
        return self._client._post_raw(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}/verify-domain", {}, base_url=self._signin()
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

    async def verify_domain(self, config_uuid: str) -> dict[str, Any]:
        """Verify the email domain's DNS TXT record (``POST /sso/config/{uuid}/verify-domain``)."""
        return await self._client._post_raw(
            f"/sso/config/{path_id(config_uuid, 'config_uuid')}/verify-domain", {}, base_url=self._signin()
        )
