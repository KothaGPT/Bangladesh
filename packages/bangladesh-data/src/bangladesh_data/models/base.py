# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from pydantic import BaseModel, ConfigDict


class BangladeshModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, frozen=True)
