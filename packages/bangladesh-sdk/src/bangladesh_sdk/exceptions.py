# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Stable error hierarchy for callers."""


class BangladeshSDKError(Exception):
    pass


class OfflineModeError(BangladeshSDKError):
    pass


class NetworkError(BangladeshSDKError):
    pass


class APIError(BangladeshSDKError):
    def __init__(
        self, message: str, *, status_code: int, response: object | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response = response
