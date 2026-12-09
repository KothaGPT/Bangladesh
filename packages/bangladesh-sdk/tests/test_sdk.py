# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import httpx
import pytest
from bangladesh_sdk import Bangladesh, AsyncBangladesh
from bangladesh_sdk.config import RetryPolicy, SDKConfig
from bangladesh_sdk.exceptions import APIError


def test_sync_offline_client():
    with Bangladesh(offline=True) as bd:
        assert bd.country.get()["name"] == "বাংলাদেশ"
        assert bd.geo.divisions() == []


def test_online_requires_https_or_localhost():
    with pytest.raises(ValueError):
        Bangladesh(base_url="http://example.com", offline=False)
    with pytest.raises(ValueError):
        Bangladesh(base_url="http://localhost.attacker.test", offline=False)


def test_sync_http_client_uses_base_url_and_locale():
    transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200, json={"data": [], "language": req.headers.get("accept-language")}
        )
    )
    client = Bangladesh(base_url="https://api.example.test", offline=False)
    assert client._http is not None
    client._http.close()
    client._http = httpx.Client(
        base_url="https://api.example.test",
        transport=transport,
        headers={"Accept-Language": "bn-BD"},
    )
    from bangladesh_sdk.core.transport import SyncTransport

    client._transport = SyncTransport(client._http, RetryPolicy(max_attempts=1))
    assert client._get("/v1/test")["language"] == "bn-BD"
    client.close()


@pytest.mark.asyncio
async def test_async_offline_client():
    async with AsyncBangladesh(offline=True) as bd:
        assert (await bd.country.get())["name"] == "বাংলাদেশ"
        assert await bd.geo.divisions() == []


def test_online_resource_unwraps_standard_api_envelope():
    transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200, json={"data": {"name": "বাংলাদেশ"}, "meta": {"language": "bn-BD"}}
        )
    )
    client = Bangladesh(base_url="https://api.example.test", offline=False)
    assert client._http is not None
    client._http.close()
    client._http = httpx.Client(
        base_url="https://api.example.test", transport=transport
    )
    from bangladesh_sdk.core.transport import SyncTransport

    client._transport = SyncTransport(client._http, RetryPolicy(max_attempts=1))
    assert client.country.get() == {"name": "বাংলাদেশ"}
    client.close()


def test_sync_transport_retries_retryable_status():
    calls = {"count": 0}

    def handler(request):
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(503, json={"detail": "retry"})
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(
        base_url="https://api.example.test", transport=httpx.MockTransport(handler)
    )
    from bangladesh_sdk.core.transport import SyncTransport

    transport = SyncTransport(
        client, RetryPolicy(max_attempts=2, base_delay=0, max_delay=0)
    )
    assert transport.get("/v1/test") == {"ok": True}
    assert calls["count"] == 2
    client.close()


def test_sync_transport_surfaces_non_retryable_http_error():
    client = httpx.Client(
        base_url="https://api.example.test",
        transport=httpx.MockTransport(
            lambda req: httpx.Response(404, json={"detail": "missing"})
        ),
    )
    from bangladesh_sdk.core.transport import SyncTransport

    with pytest.raises(APIError) as caught:
        SyncTransport(client, RetryPolicy(max_attempts=1)).get("/v1/missing")
    assert caught.value.status_code == 404
    client.close()


def test_domain_resources_are_exposed_offline():
    with Bangladesh(offline=True) as bd:
        assert bd.postal.lookup("1000") == []
        assert bd.address.search("Dhaka") == []
        assert bd.education.datasets() == []
        assert bd.domain("geo").datasets() == []


def test_memory_cache_is_used_for_get_requests():
    from bangladesh_sdk.cache.memory import MemoryCache

    calls = {"count": 0}

    def handler(request):
        calls["count"] += 1
        return httpx.Response(200, json={"data": {"n": calls["count"]}, "meta": {}})

    client = Bangladesh(
        base_url="https://api.example.test", offline=False, cache=MemoryCache(ttl=60)
    )
    assert client._http is not None
    client._http.close()
    client._http = httpx.Client(
        base_url="https://api.example.test", transport=httpx.MockTransport(handler)
    )
    from bangladesh_sdk.core.transport import SyncTransport

    client._transport = SyncTransport(client._http, RetryPolicy(max_attempts=1))
    first = client._get("/v1/test")
    second = client._get("/v1/test")
    assert first == second and calls["count"] == 1
    first["data"]["n"] = 999
    assert client._get("/v1/test")["data"]["n"] == 1
    client.close()


def test_request_path_cannot_override_origin():
    client = Bangladesh(base_url="https://api.example.test", offline=False)
    with pytest.raises(ValueError):
        client._get("https://evil.example/path")
    client.close()


def test_api_key_is_not_in_config_repr():
    client = Bangladesh(
        base_url="https://api.example.test", offline=False, api_key="very-secret"
    )
    assert "very-secret" not in repr(client.config)
    client.close()


def test_sync_domain_rejects_unicode_identifier_segment():
    client = Bangladesh(offline=True)
    with pytest.raises(ValueError):
        client.domain("ভূগোল")
    client.close()


@pytest.mark.asyncio
async def test_async_domain_rejects_unicode_identifier_segment():
    client = AsyncBangladesh(offline=True)
    with pytest.raises(ValueError):
        client.domain("ভূগোল")
    await client.aclose()


def test_request_path_rejects_dot_segments_and_query_injection():
    from bangladesh_sdk.core.request import RequestOptions

    for path in [
        "/v1/../secret",
        "/v1/%2e%2e/secret",
        "/v1/items?override=1",
        "/v1/items#fragment",
    ]:
        with pytest.raises(ValueError):
            RequestOptions(method="GET", path=path)


def test_online_base_url_rejects_path_prefix_and_invalid_port():
    for url in ["https://example.com/api", "https://example.com:99999"]:
        with pytest.raises(ValueError):
            SDKConfig(base_url=url, offline=False)


def test_memory_cache_rejects_non_finite_ttl_and_invalid_size():
    from bangladesh_sdk.cache.memory import MemoryCache

    for ttl in [float("nan"), float("inf"), -1]:
        with pytest.raises(ValueError):
            MemoryCache(ttl=ttl)
    for size in [0, True, 1.5]:
        with pytest.raises(ValueError):
            MemoryCache(max_entries=size)  # type: ignore[arg-type]


def test_memory_cache_zero_ttl_and_key_validation():
    from bangladesh_sdk.cache.memory import MemoryCache

    cache = MemoryCache(ttl=0)
    cache.set("key", "value")
    assert cache.get("key") is None
    with pytest.raises(ValueError):
        cache.set("", "value")


def test_retry_policy_caps_attempts():
    with pytest.raises(ValueError, match="between 1 and 10"):
        RetryPolicy(max_attempts=11)


def test_sdk_rejects_non_boolean_offline_flag():
    with pytest.raises(ValueError, match="offline must be a boolean"):
        SDKConfig(offline="false")  # type: ignore[arg-type]


def test_shared_cache_is_scoped_by_base_url_and_locale():
    from bangladesh_sdk.cache.memory import MemoryCache

    cache = MemoryCache(ttl=60)
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            200, json={"locale": request.headers.get("accept-language")}
        )

    clients = []
    for host, locale in [
        ("https://one.example.test", "bn-BD"),
        ("https://two.example.test", "en-BD"),
    ]:
        client = Bangladesh(base_url=host, offline=False, language=locale, cache=cache)
        assert client._http is not None
        client._http.close()
        client._http = httpx.Client(
            base_url=host,
            transport=httpx.MockTransport(handler),
            headers={"Accept-Language": locale},
        )
        from bangladesh_sdk.core.transport import SyncTransport

        client._transport = SyncTransport(client._http, RetryPolicy(max_attempts=1))
        clients.append(client)

    assert clients[0]._get("/v1/test")["locale"] == "bn-BD"
    assert clients[1]._get("/v1/test")["locale"] == "en-BD"
    assert len(calls) == 2
    for client in clients:
        client.close()


def test_sdk_rejects_boolean_and_non_numeric_timeouts_and_retry_delays():
    for timeout in [True, "10"]:
        with pytest.raises(ValueError, match="timeout"):
            SDKConfig(timeout=timeout)  # type: ignore[arg-type]
    for delay in [True, "1"]:
        with pytest.raises(ValueError, match="base_delay"):
            RetryPolicy(base_delay=delay)  # type: ignore[arg-type]


def test_postal_lookup_filters_before_pagination(tmp_path):
    import json

    records = [{"code": str(index)} for index in range(150)]
    (tmp_path / "postal.json").write_text(json.dumps(records), encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": "bd.postal.codes", "path": "postal.json"}]}),
        encoding="utf-8",
    )
    with Bangladesh(offline=True, data_dir=str(tmp_path)) as client:
        assert client.postal.lookup("149") == [{"code": "149"}]


@pytest.mark.asyncio
async def test_async_postal_lookup_filters_before_pagination(tmp_path):
    import json

    records = [{"code": str(index)} for index in range(150)]
    (tmp_path / "postal.json").write_text(json.dumps(records), encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": "bd.postal.codes", "path": "postal.json"}]}),
        encoding="utf-8",
    )
    async with AsyncBangladesh(offline=True, data_dir=str(tmp_path)) as client:
        assert await client.postal.lookup("149") == [{"code": "149"}]


def test_memory_cache_does_not_retain_oversized_values():
    from bangladesh_sdk.cache.memory import MemoryCache

    cache = MemoryCache(max_value_bytes=16)
    cache.set("large", {"payload": "x" * 100})
    assert cache.get("large") is None
    cache.set("small", {"ok": True})
    assert cache.get("small") == {"ok": True}


def test_sdk_config_rejects_invalid_base_url_whitespace():
    with pytest.raises(ValueError, match="whitespace"):
        SDKConfig(base_url="https://bad host.example", offline=False)
