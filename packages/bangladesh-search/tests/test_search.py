# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from bangladesh_search import normalize_query, search_records


def test_bengali_query_matches():
    rows = [{"id": "BD-DHA", "name_bn": "ঢাকা"}]
    assert search_records(rows, "ঢাকা") == rows


def test_empty_query_does_not_match_everything():
    assert search_records([{"id": "one"}], "   ") == []


def test_zero_result_limit_returns_empty_list():
    from bangladesh_search import search_records

    assert search_records([{"id": "one"}], "one", limit=0) == []
