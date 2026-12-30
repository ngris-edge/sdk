"""Accounts: the caller's accounts, members and invites.

Personal API keys (``ngk_``) belong to your user and run in your active
account, which can be changed with :meth:`AccountsService.switch_account`
(``POST /user/switch-account``); :meth:`AccountsService.list` and
:meth:`AccountsService.create` require a personal key or session. Account
keys (``nak_``) are pinned to one account and are refused on ``/user/*``
routes with ``403 account_key_not_allowed``.
"""

from __future__ import annotations

from typing import Any

from ngris.services._base import AsyncBaseService, BaseService, path_id, put_ref


def _invite_body(email: str, role_uuid: str) -> dict[str, Any]:
    body: dict[str, Any] = {"email": email}
    put_ref(body, "role", role_uuid, _extra=1)
    return body


class AccountsService(BaseService):
    """Sync accounts service."""

    def list(self) -> list[dict[str, Any]]:
        """The accounts the user belongs to (``GET /user/accounts``).

        Requires a personal API key (``ngk_``) or session; account keys
        (``nak_``) are refused. The active account has ``is_active: true``.
        """
        accounts: list[dict[str, Any]] = self._client._get_raw("/user/accounts").get("accounts", [])
        return accounts

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create an account owned by the user (``POST /user/accounts``).

        Requires a personal API key (``ngk_``) or session. ``data`` needs
        ``name`` (and optional ``switch: True``). Returns the new account.
        """
        account: dict[str, Any] = self._client._post_raw("/user/accounts", data).get("account", {})
        return account

    def switch_account(self, account_uuid: str) -> dict[str, Any]:
        """Switch the active account for a personal API key (``POST /user/switch-account``).

        Subsequent requests made with that personal key act in the switched
        account. Refused for account keys (``nak_``). If the target account
        enforces SSO without a verified SSO session, the response returns
        ``step_up_required`` and ``sso_login_url``.
        """
        return self._client._post_raw(
            "/user/switch-account",
            {"account_uuid": path_id(account_uuid, "account_uuid")},
        )

    def get(self) -> dict[str, Any]:
        """The active account (``GET /account``)."""
        account: dict[str, Any] = self._client._get_raw("/account").get("account", {})
        return account

    def update(self, name: str) -> None:
        """Rename the active account (``PUT /account/settings``)."""
        self._client._put_void("/account/settings", {"name": name})

    def list_members(self, page: int = 1, page_size: int = 50) -> dict[str, Any]:
        """One page of the key's account members (``GET /account/members``).

        Returns ``members``, ``seats``, ``total``, ``page`` and ``page_size``.
        """
        return self._client._get_raw("/account/members", params={"page": page, "page_size": page_size})

    def invite_member(self, email: str, role_uuid: str) -> dict[str, Any]:
        """Invite ``email`` into the key's account with the role ``role_uuid``
        (``POST /account/invites``). Returns the invitation."""
        resp = self._client._post_raw("/account/invites", _invite_body(email, role_uuid))
        invitation: dict[str, Any] = resp.get("invitation", {})
        return invitation

    def remove_member(self, user_uuid: str) -> None:
        """Remove a member from the key's account
        (``DELETE /account/members/{user_uuid}``)."""
        self._client._delete_void(f"/account/members/{path_id(user_uuid, 'user_uuid')}")


class AsyncAccountsService(AsyncBaseService):
    """Async accounts service."""

    async def list(self) -> list[dict[str, Any]]:
        accounts: list[dict[str, Any]] = (await self._client._get_raw("/user/accounts")).get("accounts", [])
        return accounts

    async def create(self, data: dict[str, Any]) -> dict[str, Any]:
        account: dict[str, Any] = (await self._client._post_raw("/user/accounts", data)).get("account", {})
        return account

    async def switch_account(self, account_uuid: str) -> dict[str, Any]:
        """Switch the active account for a personal API key (``POST /user/switch-account``)."""
        return await self._client._post_raw(
            "/user/switch-account",
            {"account_uuid": path_id(account_uuid, "account_uuid")},
        )

    async def get(self) -> dict[str, Any]:
        account: dict[str, Any] = (await self._client._get_raw("/account")).get("account", {})
        return account

    async def update(self, name: str) -> None:
        await self._client._put_void("/account/settings", {"name": name})

    async def list_members(self, page: int = 1, page_size: int = 50) -> dict[str, Any]:
        return await self._client._get_raw("/account/members", params={"page": page, "page_size": page_size})

    async def invite_member(self, email: str, role_uuid: str) -> dict[str, Any]:
        resp = await self._client._post_raw("/account/invites", _invite_body(email, role_uuid))
        invitation: dict[str, Any] = resp.get("invitation", {})
        return invitation

    async def remove_member(self, user_uuid: str) -> None:
        await self._client._delete_void(f"/account/members/{path_id(user_uuid, 'user_uuid')}")
