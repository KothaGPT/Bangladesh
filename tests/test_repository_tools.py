from __future__ import annotations

import json

import pytest

from tools.catalog.index import build_search_index
from tools.release.changelog import validate_changelog
from tools.release.version import read_package_version, validate_release_tag
from tools.validation.duplicates import find_duplicate_ids
from tools.validation.hierarchy import validate_hierarchy
from tools.validation.provenance import validate_provenance


def test_package_release_version_matches_metadata():
    version = read_package_version("bangladesh-data")
    assert version == "0.1.0"
    assert validate_release_tag("bangladesh-data", "bangladesh-data-v0.1.0") == version
    with pytest.raises(ValueError, match="does not match"):
        validate_release_tag("bangladesh-data", "bangladesh-data-v0.2.0")
    validate_changelog("bangladesh-data", version)


def test_release_package_name_is_allowlisted_by_pattern():
    with pytest.raises(ValueError, match="Unsupported package"):
        read_package_version("../../secret")


def test_duplicate_ids_are_reported_with_positions():
    duplicates = find_duplicate_ids([{"id": "a"}, {"id": "b"}, {"id": "a"}])
    assert duplicates == {"a": [0, 2]}


def test_hierarchy_detects_unknown_parent_and_cycle():
    errors = validate_hierarchy(
        [
            {"id": "a", "parent_id": "b"},
            {"id": "b", "parent_id": "a"},
            {"id": "c", "parent_id": "missing"},
        ]
    )
    assert any("hierarchy cycle" in error for error in errors)
    assert any("unknown parent_id" in error for error in errors)


def test_provenance_requires_license_and_registered_source_for_verified_data():
    errors = validate_provenance(
        {
            "status": "verified",
            "provenance": {"sources": [{"name": "Source"}]},
            "license": {"status": "pending_review"},
        }
    )
    assert any("registered source ID" in error for error in errors)
    assert any("approved redistribution rights" in error for error in errors)


def test_bilingual_catalog_index_is_deterministic(tmp_path):
    catalog = tmp_path / "catalog.json"
    output = tmp_path / "index.json"
    catalog.write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.geography.divisions",
                        "domain": "geography",
                        "name": {"en": "Divisions", "bn": "বিভাগসমূহ"},
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    result = build_search_index(catalog, output)
    assert "বিভাগসমূহ" in result["terms"]
    assert json.loads(output.read_text(encoding="utf-8")) == result


def test_dataset_schema_distribution_and_source_copy_stay_in_sync():
    from tools.development.check_schemas import main

    assert main() == 0


def test_hierarchy_rejects_blank_parent_reference():
    from tools.validation.hierarchy import validate_hierarchy

    errors = validate_hierarchy([{"id": "child", "parent_id": " "}])
    assert any("parent_id must be a non-empty string" in error for error in errors)


def test_distribution_validator_requires_exact_sdist_and_wheel(tmp_path):
    from tools.release.publish import validate_distributions

    (tmp_path / "bangladesh_data-0.1.0.tar.gz").write_bytes(b"sdist")
    (tmp_path / "bangladesh_data-0.1.0-py3-none-any.whl").write_bytes(b"wheel")
    assert len(validate_distributions("bangladesh-data", "0.1.0", tmp_path)) == 2
    (tmp_path / "bangladesh_data-0.1.0junk.whl").write_bytes(b"invalid")
    assert len(validate_distributions("bangladesh-data", "0.1.0", tmp_path)) == 2


def test_distribution_validator_rejects_missing_artifacts(tmp_path):
    from tools.release.publish import validate_distributions

    with pytest.raises(ValueError, match="Expected exactly one"):
        validate_distributions("bangladesh-data", "0.1.0", tmp_path)
