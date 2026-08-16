"""
Metadata utilities for enterprise document ingestion.

Responsibilities:
- Build document-level metadata
- Build chunk-level metadata
- Calculate SHA-256 checksums
- Create source references
- Provide database-compatible metadata
- Provide a normalized build_metadata() helper
"""

from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any


# ================================================================
# DOCUMENT METADATA
# ================================================================


class DocumentMetadata:
    """
    Creates and manages metadata for ingested enterprise documents.

    Supported document types:
        .pdf
        .docx
    """

    SUPPORTED_TYPES = {
        ".pdf": "pdf",
        ".docx": "docx",
    }

    def __init__(
        self,
        file_path: str | Path,
    ) -> None:
        self.file_path = Path(file_path)

        self._validate_file()

    # ============================================================
    # BASIC FILE METADATA
    # ============================================================

    def build(
        self,
        extra_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Build complete metadata for a document.
        """

        metadata: dict[str, Any] = {
            "filename": self.file_path.name,
            "file_path": str(self.file_path),
            "file_extension": self.file_path.suffix.lower(),
            "document_type": self.get_document_type(),
            "file_size": self.get_file_size(),
            "checksum": self.calculate_checksum(),
            "created_at": self.get_file_created_time(),
            "metadata_created_at": self._current_timestamp(),
        }

        if extra_metadata:
            metadata.update(extra_metadata)

        return metadata

    # ============================================================
    # DOCUMENT TYPE
    # ============================================================

    def get_document_type(self) -> str:
        """
        Return normalized document type.

        Examples:
            .pdf  -> pdf
            .docx -> docx
        """

        extension = self.file_path.suffix.lower()

        document_type = self.SUPPORTED_TYPES.get(
            extension
        )

        if not document_type:
            raise ValueError(
                f"Unsupported document type: {extension}"
            )

        return document_type

    # ============================================================
    # FILE SIZE
    # ============================================================

    def get_file_size(self) -> int:
        """
        Return file size in bytes.
        """

        return self.file_path.stat().st_size

    def get_file_size_kb(self) -> float:
        """
        Return file size in kilobytes.
        """

        return round(
            self.get_file_size() / 1024,
            2,
        )

    def get_file_size_mb(self) -> float:
        """
        Return file size in megabytes.
        """

        return round(
            self.get_file_size() / (1024 * 1024),
            2,
        )

    # ============================================================
    # CHECKSUM
    # ============================================================

    def calculate_checksum(
        self,
        chunk_size: int = 1024 * 1024,
    ) -> str:
        """
        Calculate SHA-256 checksum for the file.

        The checksum is useful for detecting duplicate
        documents during ingestion.
        """

        hash_object = sha256()

        with open(
            self.file_path,
            "rb",
        ) as file:

            while True:
                data = file.read(chunk_size)

                if not data:
                    break

                hash_object.update(data)

        return hash_object.hexdigest()

    # ============================================================
    # TIMESTAMPS
    # ============================================================

    def get_file_created_time(self) -> str:
        """
        Return the file creation timestamp.
        """

        timestamp = self.file_path.stat().st_ctime

        return datetime.fromtimestamp(
            timestamp,
            tz=timezone.utc,
        ).isoformat()

    @staticmethod
    def _current_timestamp() -> str:
        """
        Return the current UTC timestamp.
        """

        return datetime.now(
            timezone.utc
        ).isoformat()

    # ============================================================
    # CHUNK METADATA
    # ============================================================

    def create_chunk_metadata(
        self,
        chunk_index: int,
        content: str,
        page_number: int | None = None,
        total_chunks: int | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Create metadata for an individual RAG chunk.
        """

        metadata: dict[str, Any] = {
            "filename": self.file_path.name,
            "document_type": self.get_document_type(),
            "document_checksum": self.calculate_checksum(),
            "chunk_index": chunk_index,
            "page_number": page_number,
            "total_chunks": total_chunks,
            "character_count": len(content),
            "word_count": len(content.split()),
        }

        if page_number is not None:
            metadata["source_reference"] = (
                f"{self.file_path.name}"
                f"#page={page_number}"
            )
        else:
            metadata["source_reference"] = (
                self.file_path.name
            )

        if extra_metadata:
            metadata.update(extra_metadata)

        return metadata

    # ============================================================
    # SOURCE REFERENCE
    # ============================================================

    def create_source_reference(
        self,
        page_number: int | None = None,
        chunk_index: int | None = None,
    ) -> str:
        """
        Create a human-readable source reference.

        Examples:

            contract.pdf
            contract.pdf#page=12
            contract.pdf#page=12#chunk=4
        """

        reference = self.file_path.name

        if page_number is not None:
            reference += f"#page={page_number}"

        if chunk_index is not None:
            reference += f"#chunk={chunk_index}"

        return reference

    # ============================================================
    # DATABASE METADATA
    # ============================================================

    def to_database_metadata(
        self,
        uploaded_by: str | None = None,
    ) -> dict[str, Any]:
        """
        Create metadata compatible with the Document database model.
        """

        metadata: dict[str, Any] = {
            "filename": self.file_path.name,
            "document_type": self.get_document_type(),
            "file_path": str(self.file_path),
            "file_size": self.get_file_size(),
            "checksum": self.calculate_checksum(),
        }

        if uploaded_by:
            metadata["uploaded_by"] = uploaded_by

        return metadata

    # ============================================================
    # VALIDATION
    # ============================================================

    def _validate_file(self) -> None:
        """
        Validate the source file.
        """

        if not self.file_path.exists():
            raise FileNotFoundError(
                f"Document not found: {self.file_path}"
            )

        if not self.file_path.is_file():
            raise ValueError(
                f"Path is not a file: {self.file_path}"
            )

        extension = self.file_path.suffix.lower()

        if extension not in self.SUPPORTED_TYPES:
            raise ValueError(
                f"Unsupported document format: {extension}"
            )

    # ============================================================
    # SUMMARY
    # ============================================================

    def summary(self) -> dict[str, Any]:
        """
        Return a compact document metadata summary.
        """

        return {
            "filename": self.file_path.name,
            "document_type": self.get_document_type(),
            "file_size_bytes": self.get_file_size(),
            "file_size_kb": self.get_file_size_kb(),
            "file_size_mb": self.get_file_size_mb(),
            "checksum": self.calculate_checksum(),
        }


# ================================================================
# HELPER FUNCTIONS
# ================================================================


def get_document_metadata(
    file_path: str | Path,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Convenience function for generating document metadata.
    """

    metadata_service = DocumentMetadata(file_path)

    return metadata_service.build(
        extra_metadata=extra_metadata
    )


def calculate_file_checksum(
    file_path: str | Path,
) -> str:
    """
    Convenience function for calculating SHA-256.
    """

    metadata_service = DocumentMetadata(file_path)

    return metadata_service.calculate_checksum()


def create_source_reference(
    file_path: str | Path,
    page_number: int | None = None,
    chunk_index: int | None = None,
) -> str:
    """
    Convenience function for creating a source reference.
    """

    metadata_service = DocumentMetadata(file_path)

    return metadata_service.create_source_reference(
        page_number=page_number,
        chunk_index=chunk_index,
    )


# ================================================================
# NORMALIZED CHUNK METADATA
# ================================================================


def build_metadata(
    source: str,
    source_path: str | None = None,
    page_number: int | None = None,
    document_type: str | None = None,
    section_type: str | None = None,
    document_name: str | None = None,
    document_id: str | None = None,
    chunk_id: str | None = None,
    chunk_index: int | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build normalized metadata for a document chunk.

    This function intentionally accepts the complete set of
    metadata fields used by DocumentService._create_chunks().
    """

    metadata: dict[str, Any] = {
        "source": source,
        "source_path": source_path,
        "page_number": page_number,
        "document_type": document_type,
        "section_type": section_type,
        "document_name": document_name,
        "document_id": document_id,
        "chunk_id": chunk_id,
        "chunk_index": chunk_index,
    }

    if extra_metadata:
        metadata.update(extra_metadata)

    # Remove only None values.
    # Keep valid values such as 0 for chunk_index.
    return {
        key: value
        for key, value in metadata.items()
        if value is not None
    }