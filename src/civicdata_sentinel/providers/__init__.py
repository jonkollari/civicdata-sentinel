"""Pluggable catalogue providers."""
from .base import DatasetProvider
from .ckan import CKANProvider, FederalCanadaProvider, ProviderError

__all__ = ["DatasetProvider", "CKANProvider", "FederalCanadaProvider", "ProviderError"]
