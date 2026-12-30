from __future__ import annotations

from typing import Any

from ngris.models.billing import (
    Balance,
    CheckoutSession,
    Invoice,
    PaymentMethod,
    PortalSession,
    SubscriptionStatus,
)
from ngris.services._base import (
    AsyncBaseService,
    BaseService,
    _is_legacy_int,
    _warn_legacy,
    acollect_pages,
    collect_pages,
    renamed_kwarg,
)

# ListInvoices clamps page_size to min(maxPageSize, 100) because Stripe's own
# invoice list caps at 100 per call.
_INVOICE_PAGE_SIZE = 100


def _checkout_body(
    plan: str | int | None,
    interval: str,
    payment_method_id: str | None,
    plan_id: int | None,
) -> dict[str, Any]:
    plan = renamed_kwarg(plan, plan_id, "plan_id", "plan", _extra=1)
    if plan is None:
        raise TypeError("checkout() needs plan= (the plan's slug, e.g. \"team\")")
    body: dict[str, Any] = {"interval": interval}
    if _is_legacy_int(plan):
        # Plans are addressed by slug; a numeric plan id is the deprecated form.
        _warn_legacy("plan_id")
        body["plan_id"] = int(plan)
    else:
        body["plan"] = str(plan)
    if payment_method_id is not None:
        body["payment_method_id"] = payment_method_id
    return body


class BillingService(BaseService):
    """Sync billing service."""

    def checkout(
        self,
        plan: str | None = None,
        interval: str = "monthly",
        payment_method_id: str | None = None,
        *,
        plan_id: int | None = None,
    ) -> CheckoutSession:
        """Subscribe to, or change to, a plan identified by its slug (``"team"``).

        Charges the saved payment method directly (or schedules a downgrade)
        rather than returning a hosted checkout redirect URL.
        ``plan_id=`` (a numeric plan id) is deprecated: since 2026-11-05 the API
        answers it with 400 integer_id_unsupported.
        """
        body = _checkout_body(plan, interval, payment_method_id, plan_id)
        return self._client._post_json("/billing/checkout", body, CheckoutSession)

    def get_subscription(self) -> SubscriptionStatus:
        return self._client._get_json("/billing/subscription", SubscriptionStatus)

    def cancel(self) -> None:
        self._client._post_void("/billing/cancel", {})

    def reactivate(self) -> None:
        self._client._post_void("/billing/reactivate", {})

    def pause(self) -> None:
        self._client._post_void("/billing/pause", {})

    def resume(self) -> None:
        self._client._post_void("/billing/resume", {})

    def portal(self) -> PortalSession:
        return self._client._post_json("/billing/portal", {}, PortalSession)

    def list_payment_methods(self) -> list[PaymentMethod]:
        resp = self._client._get("/billing/payment-methods")
        data = resp.json()
        return [PaymentMethod.model_validate(item) for item in data]

    def list_invoices(self) -> list[Invoice]:
        items = collect_pages(
            lambda page, page_size: self._client._get(
                "/billing/invoices", params={"page": page, "page_size": page_size}
            ).json(),
            "invoices",
            page_size=_INVOICE_PAGE_SIZE,
        )
        return [Invoice.model_validate(item) for item in items]

    def get_balance(self) -> Balance:
        return self._client._get_json("/billing/balance", Balance)

    def validate_coupon(self, code: str, plan: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"code": code}
        if plan is not None:
            body["plan"] = plan
        return self._client._post_raw("/coupons/validate", body)


class AsyncBillingService(AsyncBaseService):
    """Async billing service."""

    async def checkout(
        self,
        plan: str | None = None,
        interval: str = "monthly",
        payment_method_id: str | None = None,
        *,
        plan_id: int | None = None,
    ) -> CheckoutSession:
        body = _checkout_body(plan, interval, payment_method_id, plan_id)
        return await self._client._post_json("/billing/checkout", body, CheckoutSession)

    async def get_subscription(self) -> SubscriptionStatus:
        return await self._client._get_json("/billing/subscription", SubscriptionStatus)

    async def cancel(self) -> None:
        await self._client._post_void("/billing/cancel", {})

    async def reactivate(self) -> None:
        await self._client._post_void("/billing/reactivate", {})

    async def pause(self) -> None:
        await self._client._post_void("/billing/pause", {})

    async def resume(self) -> None:
        await self._client._post_void("/billing/resume", {})

    async def portal(self) -> PortalSession:
        return await self._client._post_json("/billing/portal", {}, PortalSession)

    async def list_payment_methods(self) -> list[PaymentMethod]:
        resp = await self._client._get("/billing/payment-methods")
        data = resp.json()
        return [PaymentMethod.model_validate(item) for item in data]

    async def list_invoices(self) -> list[Invoice]:
        async def _fetch(page: int, page_size: int) -> Any:
            resp = await self._client._get(
                "/billing/invoices", params={"page": page, "page_size": page_size}
            )
            return resp.json()

        items = await acollect_pages(_fetch, "invoices", page_size=_INVOICE_PAGE_SIZE)
        return [Invoice.model_validate(item) for item in items]

    async def get_balance(self) -> Balance:
        return await self._client._get_json("/billing/balance", Balance)

    async def validate_coupon(self, code: str, plan: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"code": code}
        if plan is not None:
            body["plan"] = plan
        return await self._client._post_raw("/coupons/validate", body)
