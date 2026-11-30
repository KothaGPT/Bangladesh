"""Simple, explicit client lifecycle state."""

from enum import Enum


class ClientState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
