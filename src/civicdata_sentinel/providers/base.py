"""Provider contract for independent public-data catalogues."""

from abc import ABC, abstractmethod

from ..models import DatasetMetadata


class DatasetProvider(ABC):
    name: str

    @abstractmethod
    def get_dataset(self, identifier: str) -> DatasetMetadata:
        """Retrieve and normalize an individual dataset."""

    @abstractmethod
    def search(self, query: str, *, limit: int = 10) -> list[DatasetMetadata]:
        """Search datasets in a provider catalogue."""
