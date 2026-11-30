"""Typed exceptions for data access and integrity failures."""


class BangladeshDataError(Exception):
    """Base exception for the data package."""


class DatasetNotFoundError(BangladeshDataError, KeyError):
    """Dataset ID is not registered."""


class DatasetIntegrityError(BangladeshDataError):
    """Dataset bytes do not match declared integrity metadata."""


class InvalidDatasetError(BangladeshDataError):
    """Dataset metadata or content is invalid."""


class DatasetTooLargeError(BangladeshDataError):
    """Dataset payload exceeds the configured safety limit."""
