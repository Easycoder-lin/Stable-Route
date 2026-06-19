"""StableRoute-specific exceptions."""


class StableRouteError(Exception):
    """Base exception for pipeline errors."""


class ConfigError(StableRouteError):
    """Raised when configuration is invalid."""


class CollectorError(StableRouteError):
    """Raised when a collector cannot return usable data."""


class NormalizationError(StableRouteError):
    """Raised when raw data cannot be normalized."""
