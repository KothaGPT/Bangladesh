# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from typer.testing import CliRunner
from bangladesh_cli.app import app


def test_info_command():
    result = CliRunner().invoke(app, ["info"])
    assert result.exit_code == 0, result.output
    assert "Bangladesh" in result.output


def test_data_list_empty():
    result = CliRunner().invoke(app, ["data", "list"])
    assert result.exit_code == 0
    assert "No datasets" in result.output
