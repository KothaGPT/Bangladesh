# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from fastapi.testclient import TestClient
from bangladesh_api.app import create_app


def test_health_and_country():
    client = TestClient(create_app())
    assert client.get("/healthz").json() == {"status": "ok"}
    response = client.get("/v1/country", headers={"Accept-Language": "bn-BD"})
    assert response.status_code == 200 and response.json()["data"]["name"] == "বাংলাদেশ"


def test_optional_geo_data_returns_empty_page():
    response = TestClient(create_app()).get("/v1/divisions")
    assert response.json() == {
        "data": [],
        "meta": {"total": 0, "offset": 0, "limit": 100},
    }


def test_unknown_dataset_returns_404():
    assert TestClient(create_app()).get("/v1/datasets/not.there").status_code == 404


def test_unknown_domain_dataset_returns_404():
    response = TestClient(create_app()).get("/v1/domains/geography/divisions")
    assert response.status_code == 404


def test_api_key_protects_versioned_routes_but_not_health():
    client = TestClient(create_app(api_key="test-secret"))
    assert client.get("/healthz").status_code == 200
    assert client.get("/v1/country").status_code == 401
    response = client.get("/v1/country", headers={"X-API-Key": "test-secret"})
    assert response.status_code == 200


def test_request_id_is_returned():
    response = TestClient(create_app()).get("/healthz")
    assert response.headers.get("x-request-id")


def test_dataset_listing_is_paginated_and_metadata_is_available(tmp_path):
    import json
    from bangladesh_data import BangladeshData

    data_root = tmp_path / "data"
    data_root.mkdir()
    (data_root / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    (data_root / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.test.records",
                        "path": "records.json",
                        "name": {"en": "Records"},
                    },
                    {
                        "id": "bd.test.other",
                        "path": "records.json",
                        "name": {"en": "Other"},
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    client = TestClient(create_app(BangladeshData(data_dir=data_root)))
    response = client.get("/v1/datasets?offset=1&limit=1")
    assert response.status_code == 200
    assert response.json()["meta"] == {"total": 2, "offset": 1, "limit": 1}
    metadata = client.get("/v1/datasets/bd.test.records/metadata")
    assert metadata.status_code == 200
    assert metadata.json()["data"]["name"]["en"] == "Records"


def test_search_preserves_bengali_combining_marks(tmp_path):
    import json
    from bangladesh_data import BangladeshData

    data_root = tmp_path / "data"
    data_root.mkdir()
    (data_root / "records.json").write_text("[]", encoding="utf-8")
    (data_root / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.geography.divisions",
                        "path": "records.json",
                        "name": {"bn": "বিভাগসমূহ", "en": "Divisions"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    response = TestClient(create_app(BangladeshData(data_dir=data_root))).get(
        "/v1/search", params={"q": "বিভাগসমূহ"}
    )
    assert response.status_code == 200
    assert response.json()["meta"]["total"] == 1


def test_non_ascii_api_key_does_not_crash_auth_middleware():
    client = TestClient(create_app(api_key="secret"))
    response = client.get("/v1/country", headers=[(b"X-API-Key", b"\xff")])
    assert response.status_code == 401


def test_unauthorized_response_still_includes_request_id():
    response = TestClient(create_app(api_key="secret")).get("/v1/country")
    assert response.status_code == 401
    assert response.headers.get("x-request-id")


def test_cors_requires_exact_https_origins():
    import pytest
    from bangladesh_api.app import create_app

    for origin in [
        "*",
        "https://example.com/path",
        "http://example.com",
        "https://user@example.com",
    ]:
        with pytest.raises(ValueError):
            create_app(cors_origins=[origin])
    app = create_app(
        cors_origins=["https://portal.example.com", "http://localhost:3000"]
    )
    response = TestClient(app).options(
        "/v1/country",
        headers={
            "Origin": "https://portal.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"] == "https://portal.example.com"
    )


def test_domain_filtering_happens_before_pagination(tmp_path):
    import json
    from bangladesh_data import BangladeshData

    data_root = tmp_path / "data"
    data_root.mkdir()
    rows = [{"code": str(index)} for index in range(150)]
    (data_root / "postal.json").write_text(json.dumps(rows), encoding="utf-8")
    (data_root / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": "bd.postal.codes", "path": "postal.json"}]}),
        encoding="utf-8",
    )
    client = TestClient(create_app(BangladeshData(data_dir=data_root)))
    response = client.get(
        "/v1/domains/postal/codes", params={"field": "code", "value": "149"}
    )
    assert response.status_code == 200
    assert response.json()["data"] == [{"code": "149"}]
    assert response.json()["meta"]["total"] == 1


def test_domain_filter_parameters_must_be_paired():
    response = TestClient(create_app()).get(
        "/v1/domains/postal/codes", params={"field": "code"}
    )
    assert response.status_code == 400


def test_accept_language_negotiation_respects_quality_values():
    client = TestClient(create_app())
    response = client.get(
        "/v1/country", headers={"Accept-Language": "fr, en;q=0.9, bn;q=0.4"}
    )
    assert response.json()["data"]["locale"] == "en-BD"
    fallback = client.get("/v1/country", headers={"Accept-Language": "en;q=0, bn;q=0"})
    assert fallback.json()["data"]["locale"] == "bn-BD"


def test_rate_limit_returns_429_with_retry_after():
    client = TestClient(create_app(rate_limit=(2, 60)))
    assert client.get("/healthz").status_code == 200
    assert client.get("/healthz").status_code == 200
    response = client.get("/healthz")
    assert response.status_code == 429
    assert response.json()["detail"] == "Rate limit exceeded"
    assert int(response.headers["Retry-After"]) >= 1
    assert response.headers["X-Request-ID"]


def test_rate_limit_window_resets():
    now = [1_000.0]
    client = TestClient(create_app(rate_limit=(1, 60), clock=lambda: now[0]))
    assert client.get("/healthz").status_code == 200
    assert client.get("/healthz").status_code == 429
    now[0] += 61
    assert client.get("/healthz").status_code == 200


def test_rate_limit_disabled_by_default():
    client = TestClient(create_app())
    for _ in range(5):
        assert client.get("/healthz").status_code == 200


def test_rate_limit_rejects_invalid_values():
    import pytest

    with pytest.raises(ValueError):
        create_app(rate_limit=(0, 60))
    with pytest.raises(ValueError):
        create_app(rate_limit=(10, 0))
    with pytest.raises(ValueError):
        create_app(rate_limit=(True, 60))


def test_rate_limit_env_var_parsing(monkeypatch):
    monkeypatch.setenv("BANGLADESH_RATE_LIMIT", "5:30")
    client = TestClient(create_app())
    for _ in range(5):
        assert client.get("/healthz").status_code == 200
    assert client.get("/healthz").status_code == 429


def test_rate_limit_env_var_rejects_malformed(monkeypatch):
    import pytest

    monkeypatch.setenv("BANGLADESH_RATE_LIMIT", "not-a-spec")
    with pytest.raises(ValueError):
        create_app()
