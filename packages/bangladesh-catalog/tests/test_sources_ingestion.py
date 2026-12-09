# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import json
from pathlib import Path
import pytest
from bangladesh_catalog import SourceRegistry, parse_source


def test_load_source_registry(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "version: 1\nsources:\n  - id: bbs\n    name: Bangladesh Bureau of Statistics\n    url: https://bbs.gov.bd\n    license:\n      status: pending_review\n",
        encoding="utf-8",
    )
    registry = SourceRegistry.from_file(path)
    assert registry.get("bbs").license_status == "pending_review"


def test_json_and_csv_source_parsers(tmp_path):
    p = tmp_path / "records.json"
    p.write_text('[{"id":"one"}]', encoding="utf-8")
    assert parse_source(p) == [{"id": "one"}]
    c = tmp_path / "records.csv"
    c.write_text("id,name\none,ঢাকা\n", encoding="utf-8")
    assert parse_source(c) == [{"id": "one", "name": "ঢাকা"}]


def test_unsupported_source_format_is_explicit(tmp_path):
    p = tmp_path / "records.bin"
    p.write_bytes(b"x")
    with pytest.raises(ValueError, match="Unsupported"):
        parse_source(p)


def test_downloader_requires_explicit_https_host_allowlist(tmp_path):
    from bangladesh_catalog import download_source

    with pytest.raises(ValueError, match="allowlist"):
        download_source(
            "https://outside.example/file.csv",
            tmp_path / "file.csv",
            allowed_hosts={"bbs.gov.bd"},
        )
    with pytest.raises(ValueError, match="HTTPS"):
        download_source(
            "http://bbs.gov.bd/file.csv",
            tmp_path / "file.csv",
            allowed_hosts={"bbs.gov.bd"},
        )


def test_parser_enforces_configured_source_size_limit(tmp_path):
    path = tmp_path / "records.json"
    path.write_text('[{"id":"one"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="configured limit"):
        parse_source(path, max_bytes=2)


def test_source_registry_rejects_invalid_port(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "version: 1\nsources:\n  - id: bbs\n    name: BBS\n    url: https://bbs.gov.bd:99999\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="port"):
        SourceRegistry.from_file(path)


def test_source_registry_rejects_invalid_source_id(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "version: 1\nsources:\n  - id: ../outside\n    name: Invalid\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="identifier"):
        SourceRegistry.from_file(path)


def test_downloader_writes_atomically_and_verifies_sha256(tmp_path):
    import hashlib
    import httpx
    from bangladesh_catalog import download_source

    payload = b"id,name\n1,Dhaka\n"
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, content=payload)
    )
    destination = tmp_path / "download" / "records.csv"
    result = download_source(
        "https://bbs.gov.bd/records.csv",
        destination,
        allowed_hosts={"bbs.gov.bd"},
        expected_sha256=hashlib.sha256(payload).hexdigest(),
        transport=transport,
    )
    assert result == destination
    assert destination.read_bytes() == payload


def test_downloader_rejects_checksum_mismatch_without_replacing_target(tmp_path):
    import httpx
    from bangladesh_catalog import download_source

    destination = tmp_path / "records.csv"
    destination.write_bytes(b"old")
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"new"))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        download_source(
            "https://bbs.gov.bd/records.csv",
            destination,
            allowed_hosts={"bbs.gov.bd"},
            expected_sha256="0" * 64,
            transport=transport,
        )
    assert destination.read_bytes() == b"old"


def test_downloader_enforces_streamed_size_limit(tmp_path):
    import httpx
    from bangladesh_catalog import download_source

    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, content=b"0123456789")
    )
    with pytest.raises(ValueError, match="size limit"):
        download_source(
            "https://bbs.gov.bd/records.csv",
            tmp_path / "records.csv",
            allowed_hosts={"bbs.gov.bd"},
            max_bytes=4,
            transport=transport,
        )
    assert not (tmp_path / "records.csv").exists()


def test_parser_hard_limit_applies_to_actual_read(tmp_path, monkeypatch):
    path = tmp_path / "records.json"
    path.write_bytes(b"[]")
    original_open = Path.open

    class GrowingStream:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            self.stream.__enter__()
            return self

        def __exit__(self, *args):
            return self.stream.__exit__(*args)

        def read(self, size=-1):
            # Simulate a file growing after any preceding stat check.
            return b"[12345]" if size > 0 else self.stream.read(size)

    monkeypatch.setattr(
        Path,
        "open",
        lambda self, *a, **kw: (
            GrowingStream(original_open(self, *a, **kw))
            if self == path
            else original_open(self, *a, **kw)
        ),
    )
    with pytest.raises(ValueError, match="configured limit"):
        parse_source(path, max_bytes=3)


def test_source_registry_enforces_bounded_read(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("version: 1\nsources: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="configured limit"):
        SourceRegistry.from_file(path, max_bytes=3)


def test_source_registry_rejects_duplicate_yaml_keys(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "version: 1\nsources:\n  - id: bbs\n    id: duplicate\n    name: BBS\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate key"):
        SourceRegistry.from_file(path)


def test_source_registry_rejects_malformed_url_authority(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        "version: 1\nsources:\n  - id: bbs\n    name: BBS\n    url: 'https://[invalid'\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="malformed"):
        SourceRegistry.from_file(path)
