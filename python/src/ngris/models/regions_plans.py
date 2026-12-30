from __future__ import annotations

from typing import Any, Optional

from ngris.models._common import NgrisModel


class Region(NgrisModel):
    slug: str
    name: str
    display_name: str
    tunnel_server_address: str
    is_active: bool
    health_status: Optional[str] = None


class Plan(NgrisModel):
    # Plans are addressed by their slug (they have no uuid).
    slug: str
    id: Optional[int] = None  # deprecated: use slug
    name: str
    price_monthly: Optional[float] = None
    price_yearly: Optional[float] = None
    description: Optional[str] = None
    max_endpoints: Optional[int] = None
    max_tunnels: Optional[int] = None
    max_connections: Optional[int] = None
    max_bandwidth: Optional[int] = None
    allowed_protocols: Optional[str] = None
    allowed_regions: Optional[str] = None
    billing_model: Optional[str] = None
    is_purchasable: Optional[bool] = None
    entitlements: Optional[dict[str, Any]] = None
    plan_limits: Optional[dict[str, Any]] = None


class Addon(NgrisModel):
    id: Optional[int] = None  # deprecated: add-ons are addressed by ``key``
    key: str
    name: str
    description: Optional[str] = None
    enabled: Optional[bool] = None
    unit_amount_cents: int
    currency: str
    interval: Optional[str] = None


__all__ = ["Region", "Plan", "Addon"]
