"""``domains.delete_dns_record`` passes a 404 on; the other deletes take it as done.

At Route 53, Namecheap and cPanel a record's id comes from what the record is, so a 404 can
also mean that the record has changed since it was listed and is still in the zone. A
program that hears nothing would believe that it is gone.
"""

from __future__ import annotations

import pytest

from ngris import NotFoundError

DOMAIN = "019bb1e4-e785-77d2-9966-c3cff31d0a0e"
RECORD = f"/domains/self/{DOMAIN}/dns-records/5f0c"
CHANGED = {"error": "This DNS record has changed or is gone. Reload the list and try again."}


def test_a_dns_record_that_is_not_there_is_an_error(client, mock_api):
    mock_api.delete(RECORD).respond(404, json=CHANGED)
    with pytest.raises(NotFoundError, match="has changed or is gone"):
        client.domains.delete_dns_record(DOMAIN, "5f0c")


async def test_a_dns_record_that_is_not_there_is_an_error_async(async_client, mock_api):
    mock_api.delete(RECORD).respond(404, json=CHANGED)
    with pytest.raises(NotFoundError, match="has changed or is gone"):
        await async_client.domains.delete_dns_record(DOMAIN, "5f0c")


def test_a_deleted_dns_record_says_nothing(client, mock_api):
    mock_api.delete(RECORD).respond(200, json={"status": "deleted"})
    assert client.domains.delete_dns_record(DOMAIN, "5f0c") is None


async def test_a_deleted_dns_record_says_nothing_async(async_client, mock_api):
    mock_api.delete(RECORD).respond(200, json={"status": "deleted"})
    assert await async_client.domains.delete_dns_record(DOMAIN, "5f0c") is None


def test_another_delete_still_takes_a_404_as_done(client, mock_api):
    mock_api.delete(f"/domains/self/{DOMAIN}").respond(404, json={"error": "Not found"})
    assert client.domains.delete(DOMAIN) is None
