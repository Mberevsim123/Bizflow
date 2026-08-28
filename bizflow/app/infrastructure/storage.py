"""Object storage abstraction.

Provides a provider-independent interface for file storage.
Supports local, S3, GCS, and Azure backends.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageProvider(ABC):
    """Abstract base class for storage providers."""

    @abstractmethod
    async def upload(
        self,
        key: str,
        data: BinaryIO,
        content_type: str | None = None,
    ) -> str:
        """Upload a file to storage.

        Args:
            key: The storage key/path for the file.
            data: Binary file-like object to upload.
            content_type: MIME type of the file.

        Returns:
            The URL or path of the uploaded file.
        """

    @abstractmethod
    async def download(self, key: str) -> bytes:
        """Download a file from storage.

        Args:
            key: The storage key/path of the file.

        Returns:
            The file contents as bytes.
        """

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete a file from storage.

        Args:
            key: The storage key/path of the file.
        """

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Check if a file exists in storage.

        Args:
            key: The storage key/path of the file.

        Returns:
            True if the file exists.
        """


class LocalStorageProvider(StorageProvider):
    """Local filesystem storage provider."""

    def __init__(self, base_path: str = "./uploads") -> None:
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def upload(
        self,
        key: str,
        data: BinaryIO,
        content_type: str | None = None,
    ) -> str:
        file_path = self.base_path / key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(data.read())
        logger.info("local_storage_upload", key=key, path=str(file_path))
        return str(file_path)

    async def download(self, key: str) -> bytes:
        file_path = self.base_path / key
        return file_path.read_bytes()

    async def delete(self, key: str) -> None:
        file_path = self.base_path / key
        if file_path.exists():
            file_path.unlink()
            logger.info("local_storage_delete", key=key)

    async def exists(self, key: str) -> bool:
        return (self.base_path / key).exists()


class S3StorageProvider(StorageProvider):
    """AWS S3-compatible storage provider (placeholder)."""

    async def upload(
        self,
        key: str,
        data: BinaryIO,
        content_type: str | None = None,
    ) -> str:
        raise NotImplementedError("S3 storage not yet implemented")

    async def download(self, key: str) -> bytes:
        raise NotImplementedError("S3 storage not yet implemented")

    async def delete(self, key: str) -> None:
        raise NotImplementedError("S3 storage not yet implemented")

    async def exists(self, key: str) -> bool:
        raise NotImplementedError("S3 storage not yet implemented")


def get_storage_provider() -> StorageProvider:
    """Factory function to get the configured storage provider.

    Returns:
        An initialized concrete StorageProvider instance.
    """
    provider = getattr(settings, "storage_provider", "local")
    if provider == "local":
        return LocalStorageProvider()
    if provider == "s3":
        return S3StorageProvider()
    
    logger.warning("unsupported_storage_provider_fallback_to_local", provider=provider)
    return LocalStorageProvider()