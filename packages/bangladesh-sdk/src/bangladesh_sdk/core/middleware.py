# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transport middleware protocol for request instrumentation."""

from typing import Any, Protocol
from .request import RequestOptions


class Middleware(Protocol):
    def before_request(self, request: RequestOptions) -> RequestOptions: ...
    def after_response(self, request: RequestOptions, response: Any) -> Any: ...
