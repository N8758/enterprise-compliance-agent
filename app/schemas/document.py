"""
Pydantic schemas for document ingestion and management.

Used by:

- POST /documents
- POST /ingest
- GET /documents
- GET /documents/{document_id}
- DELETE /documents/{document_id}

The document pipeline is:

Upload
   ↓
DocumentRequest
   ↓
Document Service
   ↓
PDF/DOCX Loader
   ↓
Chunking
   ↓
Embeddings
   ↓
FAISS
   ↓
PostgreSQL metadata
"""

from datetime import datetime
from typing import Any

from pydantic import (
    Field,
    field_validator,
)

from app.schemas.common import (
    APIBaseModel,
    PaginatedResponse,
)


# ============================================================
# DOCUMENT CATEGORIES
# ============================================================

DOCUMENT_CATEGORIES = {
    "CONTRACT",
    "HR",
    "SUPPORT",
    "POLICY",
    "LEGAL",
    "FINANCE",
    "GENERAL",
}


# ============================================================
# DOCUMENT STATUS
# ============================================================

DOCUMENT_STATUSES = {
    "UPLOADED",
    "PROCESSING",
    "INDEXED",
    "FAILED",
    "ARCHIVED",
}


# ============================================================
# DOCUMENT TYPE
# ============================================================

DOCUMENT_TYPES = {
    "PDF",
    "DOCX",
    "TXT",
}


# ============================================================
# DOCUMENT UPLOAD REQUEST
# ============================================================

class DocumentUploadRequest(APIBaseModel):
    """
    Metadata supplied when uploading a document.

    The actual file is received through FastAPI UploadFile.
    """

    category: str = Field(
        default="GENERAL",
        description="Enterprise document category.",
    )

    description: str | None = Field(
        default=None,
        max_length=2_000,
        description="Optional document description.",
    )

    department: str | None = Field(
        default=None,
        max_length=200,
        description="Business department associated with document.",
    )

    tags: list[str] = Field(
        default_factory=list,
        description="Document tags.",
    )

    is_sensitive: bool = Field(
        default=False,
        description="Whether document contains sensitive information.",
    )

    @field_validator(
        "category"
    )
    @classmethod
    def validate_category(
        cls,
        value: str,
    ) -> str:
        """
        Validate document category.
        """

        value = value.strip().upper()

        if value not in DOCUMENT_CATEGORIES:
            raise ValueError(
                "Invalid document category. "
                "Allowed values: "
                + ", ".join(
                    sorted(
                        DOCUMENT_CATEGORIES
                    )
                )
            )

        return value

    @field_validator(
        "tags"
    )
    @classmethod
    def validate_tags(
        cls,
        value: list[str],
    ) -> list[str]:
        """
        Normalize tags.
        """

        cleaned = []

        for tag in value:

            tag = str(
                tag
            ).strip()

            if tag:
                cleaned.append(
                    tag.lower()
                )

        return list(
            dict.fromkeys(
                cleaned
            )
        )


# ============================================================
# DOCUMENT RESPONSE
# ============================================================

class DocumentResponse(APIBaseModel):
    """
    Document metadata returned by the API.
    """

    document_id: str

    filename: str

    original_filename: str | None = None

    document_type: str

    category: str = "GENERAL"

    description: str | None = None

    department: str | None = None

    tags: list[str] = Field(
        default_factory=list
    )

    file_size: int = Field(
        default=0,
        ge=0,
    )

    page_count: int | None = Field(
        default=None,
        ge=0,
    )

    chunk_count: int = Field(
        default=0,
        ge=0,
    )

    status: str = "UPLOADED"

    is_sensitive: bool = False

    uploaded_by: str | None = None

    created_at: datetime | None = None

    updated_at: datetime | None = None

    indexed_at: datetime | None = None

    error_message: str | None = None


# ============================================================
# DOCUMENT LIST RESPONSE
# ============================================================

class DocumentListResponse(
    PaginatedResponse
):
    """
    Paginated document list.
    """

    items: list[DocumentResponse] = Field(
        default_factory=list
    )


# ============================================================
# DOCUMENT UPDATE REQUEST
# ============================================================

class DocumentUpdateRequest(APIBaseModel):
    """
    Update document metadata.
    """

    category: str | None = None

    description: str | None = Field(
        default=None,
        max_length=2_000,
    )

    department: str | None = Field(
        default=None,
        max_length=200,
    )

    tags: list[str] | None = None

    is_sensitive: bool | None = None

    @field_validator(
        "category"
    )
    @classmethod
    def validate_category(
        cls,
        value: str | None,
    ) -> str | None:
        """
        Validate category when provided.
        """

        if value is None:
            return None

        value = value.strip().upper()

        if value not in DOCUMENT_CATEGORIES:
            raise ValueError(
                "Invalid document category."
            )

        return value

    @field_validator(
        "tags"
    )
    @classmethod
    def validate_tags(
        cls,
        value: list[str] | None,
    ) -> list[str] | None:
        """
        Normalize tags.
        """

        if value is None:
            return None

        cleaned = []

        for tag in value:

            tag = str(
                tag
            ).strip()

            if tag:
                cleaned.append(
                    tag.lower()
                )

        return list(
            dict.fromkeys(
                cleaned
            )
        )


# ============================================================
# DOCUMENT INGESTION RESPONSE
# ============================================================

class DocumentIngestionResponse(
    APIBaseModel
):
    """
    Response returned after document ingestion.
    """

    success: bool = True

    document_id: str

    filename: str

    status: str

    chunks_created: int = Field(
        default=0,
        ge=0,
    )

    embeddings_created: int = Field(
        default=0,
        ge=0,
    )

    indexed: bool = False

    message: str

    error: str | None = None


# ============================================================
# DOCUMENT CHUNK
# ============================================================

class DocumentChunk(APIBaseModel):
    """
    Represents a chunk stored in the FAISS metadata layer.
    """

    chunk_id: str

    document_id: str

    text: str

    chunk_index: int = Field(
        ge=0
    )

    page: int | None = Field(
        default=None,
        ge=1,
    )

    source: str | None = None

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )


# ============================================================
# DOCUMENT INDEX INFORMATION
# ============================================================

class DocumentIndexInfo(APIBaseModel):
    """
    Information about document indexing.
    """

    document_id: str

    index_name: str = "documents"

    chunk_count: int = Field(
        default=0,
        ge=0,
    )

    embedding_dimension: int = Field(
        default=0,
        ge=0,
    )

    indexed: bool = False

    indexed_at: datetime | None = None

    index_version: str | None = None


# ============================================================
# DOCUMENT SEARCH REQUEST
# ============================================================

class DocumentSearchRequest(APIBaseModel):
    """
    Request for document metadata search.
    """

    query: str | None = Field(
        default=None,
        max_length=500,
    )

    category: str | None = None

    department: str | None = None

    status: str | None = None

    page: int = Field(
        default=1,
        ge=1,
    )

    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
    )

    @field_validator(
        "category"
    )
    @classmethod
    def validate_search_category(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in DOCUMENT_CATEGORIES:
            raise ValueError(
                "Invalid document category."
            )

        return value

    @field_validator(
        "status"
    )
    @classmethod
    def validate_search_status(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in DOCUMENT_STATUSES:
            raise ValueError(
                "Invalid document status."
            )

        return value