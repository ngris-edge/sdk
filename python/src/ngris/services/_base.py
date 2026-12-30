from __future__ import annotations

import warnings
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ngris._base_client import AsyncBaseClient, SyncBaseClient


# Public ids (ngris API, 2026-10): every object is addressed by its ``uuid``.
# Integer ids are no longer accepted: since 2026-11-05 the API answers them
# with 400 integer_id_unsupported. The SDK still passes an integer through,
# with a DeprecationWarning.
PUBLIC_IDS_DOCS = "https://ngris.com/docs/public-ids"


def _is_legacy_int(value: object) -> bool:
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, str) and value.isascii() and value.isdigit()


# The warnings point at the SDK user's call: _warn_* -> helper -> service
# method -> caller is stacklevel 4; ``extra`` adds the frames of a body-building
# function between the helper and the service method.
def _warn_legacy(what: str, extra: int = 0) -> None:
    warnings.warn(
        f"{what}: integer ids are no longer accepted; since 2026-11-05 the ngris API "
        f"answers them with 400 integer_id_unsupported. Pass the resource's uuid instead "
        f"(see {PUBLIC_IDS_DOCS})",
        DeprecationWarning,
        stacklevel=4 + extra,
    )


def _warn_renamed(old: str, new: str, extra: int = 0) -> None:
    warnings.warn(
        f"{old}= is deprecated; use {new}= (see {PUBLIC_IDS_DOCS})",
        DeprecationWarning,
        stacklevel=4 + extra,
    )


def path_id(value: str | int, name: str) -> str:
    """Return the path segment for a resource id: the resource's uuid.

    A legacy integer id is passed through unchanged, with a DeprecationWarning;
    the API refuses it since 2026-11-05 (400 integer_id_unsupported).
    """
    if _is_legacy_int(value):
        _warn_legacy(name)
    return str(value)


def put_ref(body: dict[str, Any], base: str, value: str | int | None, *, _extra: int = 0) -> None:
    """Set a reference to another object on a request body.

    A uuid is sent as ``<base>_uuid``. A legacy integer id is sent under the
    deprecated ``<base>_id`` name, with a DeprecationWarning; the API refuses
    it since 2026-11-05 (400 integer_id_unsupported). ``None`` sets nothing.
    """
    if value is None:
        return
    if _is_legacy_int(value):
        _warn_legacy(f"{base}_id", _extra)
        body[f"{base}_id"] = int(value)
        return
    body[f"{base}_uuid"] = str(value)


def renamed_kwarg(new_value: Any, old_value: Any, old: str, new: str, *, _extra: int = 0) -> Any:
    """Resolve a keyword argument that was renamed (``old`` -> ``new``).

    Passing the old name still works, with a DeprecationWarning; passing both
    is an error.
    """
    if old_value is None:
        return new_value
    if new_value is not None:
        raise TypeError(f"pass {new}= only, not both {new}= and {old}=")
    _warn_renamed(old, new, _extra)
    return old_value


# Largest page size the ngris API accepts (api-server maxPageSize()).
DEFAULT_COLLECT_PAGE_SIZE = 200


def unwrap_list(data: Any, key: str = "items") -> list[dict[str, Any]]:
    """Return the list inside a paginated/enveloped JSON object, or a bare list.

    Raises ``KeyError`` if ``data`` is a dict without ``key`` so schema drift
    never silently looks like an empty list.
    """
    if isinstance(data, dict):
        return list(data[key] or [])
    return list(data)


def _page_bounds(data: dict[str, Any], default_page_size: int) -> tuple[int | None, int]:
    """Read ``(total, effective_page_size)`` from top-level or nested ``pagination``."""
    pagination = data.get("pagination")
    meta = pagination if isinstance(pagination, dict) else None
    raw_total = data.get("total")
    if raw_total is None and meta is not None:
        raw_total = meta.get("total")
    total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else None

    raw_size = data.get("page_size")
    if raw_size is None and meta is not None:
        raw_size = meta.get("page_size") or meta.get("limit")
    eff_size = raw_size if isinstance(raw_size, int) and raw_size > 0 else default_page_size
    return total, eff_size


def collect_pages(
    fetch_page: Callable[[int, int], Any],
    key: str = "items",
    page_size: int = DEFAULT_COLLECT_PAGE_SIZE,
) -> list[dict[str, Any]]:
    """Walk every page of a paginated list endpoint until ``total`` is reached."""
    out: list[dict[str, Any]] = []
    page = 1
    while True:
        data = fetch_page(page, page_size)
        if not isinstance(data, dict):
            return list(data)
        batch = list(data[key] or [])
        out.extend(batch)
        total, eff_size = _page_bounds(data, page_size)
        if not batch:
            break
        if total is not None:
            if len(out) >= total:
                break
        elif len(batch) < eff_size:
            break
        page += 1
    return out


async def acollect_pages(
    fetch_page: Callable[[int, int], Awaitable[Any]],
    key: str = "items",
    page_size: int = DEFAULT_COLLECT_PAGE_SIZE,
) -> list[dict[str, Any]]:
    """Async counterpart to :func:`collect_pages`."""
    out: list[dict[str, Any]] = []
    page = 1
    while True:
        data = await fetch_page(page, page_size)
        if not isinstance(data, dict):
            return list(data)
        batch = list(data[key] or [])
        out.extend(batch)
        total, eff_size = _page_bounds(data, page_size)
        if not batch:
            break
        if total is not None:
            if len(out) >= total:
                break
        elif len(batch) < eff_size:
            break
        page += 1
    return out


class BaseService:
    """Base class for sync service modules."""

    def __init__(self, client: SyncBaseClient) -> None:
        self._client = client


class AsyncBaseService:
    """Base class for async service modules."""

    def __init__(self, client: AsyncBaseClient) -> None:
        self._client = client
