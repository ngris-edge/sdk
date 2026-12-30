from __future__ import annotations

from typing import Any

from ngris.services._base import AsyncBaseService, BaseService, path_id, unwrap_list


def _conditions(data: Any) -> list[dict[str, Any]]:
    # GET /firewall/policies/{uuid}/conditions answers {"conditions": [...]}.
    return unwrap_list(data, "conditions")


class FirewallService(BaseService):
    """Sync firewall service."""

    # --- Policies ---

    def list_policies(self) -> list[dict[str, Any]]:
        resp = self._client._get("/firewall/policies")
        return unwrap_list(resp.json(), "policies")

    def create_policy(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._post_raw("/firewall/policies", data)

    def get_policy(self, policy_uuid: str) -> dict[str, Any]:
        return self._client._get_raw(f"/firewall/policies/{policy_uuid}")

    def update_policy(self, policy_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._put_raw(f"/firewall/policies/{policy_uuid}", data)

    def delete_policy(self, policy_uuid: str) -> None:
        self._client._delete_void(f"/firewall/policies/{policy_uuid}")

    def reorder_policies(self, ordered_uuids: list[str]) -> dict[str, Any]:
        """Set evaluation priority order for firewall policies (``POST /firewall/policies/reorder``)."""
        return self._client._post_raw(
            "/firewall/policies/reorder",
            {"ordered_uuids": [path_id(u, "policy_uuid") for u in ordered_uuids]},
        )

    # --- Conditions ---

    def list_conditions(self, policy_uuid: str) -> list[dict[str, Any]]:
        resp = self._client._get(f"/firewall/policies/{policy_uuid}/conditions")
        return _conditions(resp.json())

    def create_condition(self, policy_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._post_raw(f"/firewall/policies/{policy_uuid}/conditions", data)

    def update_condition(self, policy_uuid: str, condition_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._put_raw(
            f"/firewall/policies/{policy_uuid}/conditions/{condition_uuid}", data
        )

    def delete_condition(self, policy_uuid: str, condition_uuid: str) -> None:
        self._client._delete_void(f"/firewall/policies/{policy_uuid}/conditions/{condition_uuid}")

    # --- Rate limits ---

    def list_rate_limits(self) -> list[dict[str, Any]]:
        resp = self._client._get("/firewall/rate-limits")
        return unwrap_list(resp.json(), "rules")

    def create_rate_limit(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._post_raw("/firewall/rate-limits", data)

    def get_rate_limit(self, rule_uuid: str) -> dict[str, Any]:
        return self._client._get_raw(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}")

    def update_rate_limit(self, rule_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._client._put_raw(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}", data)

    def delete_rate_limit(self, rule_uuid: str) -> None:
        self._client._delete_void(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}")

    def toggle_rate_limit(self, rule_uuid: str, status: str) -> dict[str, Any]:
        """Switch a rate-limit rule's status (``active``, ``inactive``, or ``disabled``)."""
        return self._client._put_raw(
            f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}/toggle",
            {"status": status},
        )


class AsyncFirewallService(AsyncBaseService):
    """Async firewall service."""

    # --- Policies ---

    async def list_policies(self) -> list[dict[str, Any]]:
        resp = await self._client._get("/firewall/policies")
        return unwrap_list(resp.json(), "policies")

    async def create_policy(self, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._post_raw("/firewall/policies", data)

    async def get_policy(self, policy_uuid: str) -> dict[str, Any]:
        return await self._client._get_raw(f"/firewall/policies/{policy_uuid}")

    async def update_policy(self, policy_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._put_raw(f"/firewall/policies/{policy_uuid}", data)

    async def delete_policy(self, policy_uuid: str) -> None:
        await self._client._delete_void(f"/firewall/policies/{policy_uuid}")

    async def reorder_policies(self, ordered_uuids: list[str]) -> dict[str, Any]:
        """Set evaluation priority order for firewall policies (``POST /firewall/policies/reorder``)."""
        return await self._client._post_raw(
            "/firewall/policies/reorder",
            {"ordered_uuids": [path_id(u, "policy_uuid") for u in ordered_uuids]},
        )

    # --- Conditions ---

    async def list_conditions(self, policy_uuid: str) -> list[dict[str, Any]]:
        resp = await self._client._get(f"/firewall/policies/{policy_uuid}/conditions")
        return _conditions(resp.json())

    async def create_condition(self, policy_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._post_raw(f"/firewall/policies/{policy_uuid}/conditions", data)

    async def update_condition(self, policy_uuid: str, condition_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._put_raw(
            f"/firewall/policies/{policy_uuid}/conditions/{condition_uuid}", data
        )

    async def delete_condition(self, policy_uuid: str, condition_uuid: str) -> None:
        await self._client._delete_void(f"/firewall/policies/{policy_uuid}/conditions/{condition_uuid}")

    # --- Rate limits ---

    async def list_rate_limits(self) -> list[dict[str, Any]]:
        resp = await self._client._get("/firewall/rate-limits")
        return unwrap_list(resp.json(), "rules")

    async def create_rate_limit(self, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._post_raw("/firewall/rate-limits", data)

    async def get_rate_limit(self, rule_uuid: str) -> dict[str, Any]:
        return await self._client._get_raw(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}")

    async def update_rate_limit(self, rule_uuid: str, data: dict[str, Any]) -> dict[str, Any]:
        return await self._client._put_raw(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}", data)

    async def delete_rate_limit(self, rule_uuid: str) -> None:
        await self._client._delete_void(f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}")

    async def toggle_rate_limit(self, rule_uuid: str, status: str) -> dict[str, Any]:
        """Switch a rate-limit rule's status (``active``, ``inactive``, or ``disabled``)."""
        return await self._client._put_raw(
            f"/firewall/rate-limits/{path_id(rule_uuid, 'rule_uuid')}/toggle",
            {"status": status},
        )
