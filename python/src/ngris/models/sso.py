from __future__ import annotations

from typing import Any, Optional

from ngris.models._common import NgrisModel


class SSOConfig(NgrisModel):
    uuid: Optional[str] = None
    account_uuid: Optional[str] = None
    # Deprecated: the API no longer sends the integer ids below
    # (https://ngris.com/docs/public-ids). Use the *uuid fields.
    id: Optional[int] = None
    account_id: Optional[int] = None
    email_domain: str
    provider_type: str
    client_id: str = ""
    auth_url: Optional[str] = None
    token_url: Optional[str] = None
    userinfo_url: Optional[str] = None
    issuer: Optional[str] = None
    jwks_url: Optional[str] = None
    scopes: Optional[str] = None
    status: str = ""
    enforced: bool = False
    domain_verified: bool = False
    domain_verify_record_name: Optional[str] = None
    domain_verify_record_value: Optional[str] = None
    saml: Optional[dict[str, Any]] = None


__all__ = ["SSOConfig"]
