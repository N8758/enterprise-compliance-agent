"""
Document management API routes.

Endpoints:

POST   /documents
GET    /documents
GET    /documents/stats
GET    /documents/{document_id}
PATCH  /documents/{document_id}
DELETE /documents/{document_id}
POST   /documents/{document_id}/reindex

Document pipeline:

Upload
    ↓
Document Service
    ↓
Loader
    ↓
Chunker
    ↓
Embeddings
    ↓
FAISS
    ↓
PostgreSQL metadata
"""

import inspect
import os
import uuid
import traceback
from pathlib import Path
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from app.auth.dependencies import require_permission

from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    DocumentUpdateRequest,
    DocumentIngestionResponse,
)

from app.services.document_service import (
    get_document_service,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# ============================================================
# CONFIGURATION
# ============================================================

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
}

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}

MAX_FILE_SIZE = int(
    os.getenv(
        "MAX_DOCUMENT_SIZE_BYTES",
        str(25 * 1024 * 1024),
    )
)


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

@router.post(
    "",
    response_model=DocumentIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(
        ...,
        description="PDF, DOCX or TXT document.",
    ),
    category: str = Form(
        default="GENERAL",
    ),
    description: str | None = Form(
        default=None,
    ),
    department: str | None = Form(
        default=None,
    ),
    is_sensitive: bool = Form(
        default=False,
    ),
    current_user=Depends(
        require_permission(
            "document:upload",
        )
    ),
):
    """
    Upload and index a new enterprise document.
    """

    # --------------------------------------------------------
    # Validate filename
    # --------------------------------------------------------

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    original_filename = Path(
        file.filename
    ).name

    extension = Path(
        original_filename
    ).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Unsupported document type. "
                "Only PDF, DOCX and TXT files are allowed."
            ),
        )

    # --------------------------------------------------------
    # Validate content type
    # --------------------------------------------------------

    if (
        file.content_type
        and file.content_type not in ALLOWED_CONTENT_TYPES
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported document content type.",
        )

    # --------------------------------------------------------
    # Read uploaded file
    # --------------------------------------------------------

    try:
        contents = await file.read()

    except Exception as exc:
        _log_error(
            "DOCUMENT FILE READ ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to read uploaded file.",
        ) from exc

    # --------------------------------------------------------
    # Validate file
    # --------------------------------------------------------

    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                "Document exceeds the maximum allowed size "
                f"of {MAX_FILE_SIZE // (1024 * 1024)} MB."
            ),
        )

    # --------------------------------------------------------
    # User ID
    # --------------------------------------------------------

    user_id = _get_user_id(
        current_user
    )

    # --------------------------------------------------------
    # Document ID
    # --------------------------------------------------------

    document_id = str(
        uuid.uuid4()
    )

    # --------------------------------------------------------
    # Category
    # --------------------------------------------------------

    category = (
        category.strip().upper()
        if category
        else "GENERAL"
    )

    # --------------------------------------------------------
    # Service
    # --------------------------------------------------------

    document_service = (
        get_document_service()
    )

    try:
        result = await _call_upload_service(
            service=document_service,
            file_path=None,
            document_id=document_id,
            filename=original_filename,
            contents=contents,
            content_type=file.content_type,
            category=category,
            description=description,
            department=department,
            is_sensitive=is_sensitive,
            user_id=(
                str(user_id)
                if user_id is not None
                else None
            ),
        )

        result = _to_dict(result)

        return DocumentIngestionResponse(
            success=True,
            document_id=str(
                result.get(
                    "document_id",
                    document_id,
                )
            ),
            filename=str(
                result.get(
                    "filename",
                    original_filename,
                )
            ),
            status=str(
                result.get(
                    "status",
                    "INDEXED",
                )
            ),
            chunks_created=_safe_int(
                result.get(
                    "chunks_created",
                    result.get(
                        "chunk_count",
                        0,
                    ),
                )
            ),
            embeddings_created=_safe_int(
                result.get(
                    "embeddings_created",
                    result.get(
                        "chunk_count",
                        0,
                    ),
                )
            ),
            indexed=bool(
                result.get(
                    "indexed",
                    True,
                )
            ),
            message=str(
                result.get(
                    "message",
                    "Document uploaded and indexed successfully.",
                )
            ),
            error=result.get(
                "error"
            ),
        )

    except HTTPException:
        raise

    except ValueError as exc:
        _log_error(
            "DOCUMENT UPLOAD VALIDATION ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except FileNotFoundError as exc:
        _log_error(
            "DOCUMENT FILE NOT FOUND",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        _log_error(
            "DOCUMENT UPLOAD ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


# ============================================================
# LIST DOCUMENTS
# ============================================================

@router.get(
    "",
    response_model=DocumentListResponse,
)
def list_documents(
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    category: str | None = Query(
        default=None,
    ),
    department: str | None = Query(
        default=None,
    ),
    status_filter: str | None = Query(
        default=None,
        alias="status",
    ),
    search: str | None = Query(
        default=None,
        max_length=500,
    ),
    current_user=Depends(
        require_permission(
            "document:read",
        )
    ),
):
    """
    Return paginated enterprise documents.
    """

    document_service = (
        get_document_service()
    )

    user_id = _get_user_id(
        current_user
    )

    try:
        result = _call_service_method(
            document_service,
            [
                "list_documents",
                "get_documents",
                "search_documents",
            ],
            page=page,
            page_size=page_size,
            category=(
                category.upper()
                if category
                else None
            ),
            department=department,
            status=status_filter,
            search=search,
            user_id=(
                str(user_id)
                if user_id is not None
                else None
            ),
        )

        return _build_document_list_response(
            result
        )

    except HTTPException:
        raise

    except Exception as exc:
        _log_error(
            "DOCUMENT LIST ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve documents.",
        ) from exc


# ============================================================
# DOCUMENT STATS
#
# IMPORTANT:
# This MUST appear before /{document_id}.
#
# Otherwise:
#
# GET /documents/stats
#
# can be interpreted as:
#
# GET /documents/{document_id}
#
# with document_id = "stats".
# ============================================================

@router.get(
    "/stats",
)
def get_document_stats(
    current_user=Depends(
        require_permission(
            "document:read",
        )
    ),
):
    """
    Return document statistics.

    The service is checked for a dedicated statistics method.

    If the service does not have one, the endpoint falls back
    to the document listing service.
    """

    document_service = (
        get_document_service()
    )

    try:
        # ----------------------------------------------------
        # First try a dedicated stats method.
        # ----------------------------------------------------

        stats_method_names = [
            "get_document_stats",
            "document_stats",
            "get_stats",
            "get_statistics",
        ]

        for method_name in stats_method_names:
            method = getattr(
                document_service,
                method_name,
                None,
            )

            if not callable(method):
                continue

            result = method()

            if inspect.isawaitable(result):
                # Stats route is synchronous, so do not use
                # asyncio.run() here.
                #
                # This branch is intentionally handled separately
                # below by raising a clear error if an async-only
                # method is encountered.
                raise RuntimeError(
                    f"Document service method '{method_name}' "
                    "is asynchronous. Add a synchronous stats "
                    "method to DocumentService."
                )

            data = _to_dict(
                result
            )

            return _normalize_stats(
                data
            )

        # ----------------------------------------------------
        # Fallback to list_documents/get_documents.
        # ----------------------------------------------------

        result = _call_service_method(
            document_service,
            [
                "list_documents",
                "get_documents",
                "search_documents",
            ],
            page=1,
            page_size=100,
            category=None,
            department=None,
            status=None,
            search=None,
            user_id=None,
        )

        return _calculate_stats_from_documents(
            result
        )

    except HTTPException:
        raise

    except Exception as exc:
        _log_error(
            "DOCUMENT STATS ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve document statistics.",
        ) from exc


# ============================================================
# GET SINGLE DOCUMENT
# ============================================================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: str,
    current_user=Depends(
        require_permission(
            "document:read",
        )
    ),
):
    """
    Get document metadata by ID.
    """

    document_service = (
        get_document_service()
    )

    try:
        result = _call_service_method(
            document_service,
            [
                "get_document",
                "get_by_id",
                "get_document_by_id",
            ],
            document_id=document_id,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        return DocumentResponse(
            **_document_to_dict(
                result
            )
        )

    except HTTPException:
        raise

    except Exception as exc:
        _log_error(
            "GET DOCUMENT ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve document.",
        ) from exc


# ============================================================
# UPDATE DOCUMENT
# ============================================================

@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
)
def update_document(
    document_id: str,
    request: DocumentUpdateRequest,
    current_user=Depends(
        require_permission(
            "document:upload",
        )
    ),
):
    """
    Update document metadata.
    """

    document_service = (
        get_document_service()
    )

    update_data = request.model_dump(
        exclude_none=True
    )

    try:
        result = _call_service_method(
            document_service,
            [
                "update_document",
            ],
            document_id=document_id,
            data=update_data,
            **update_data,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        return DocumentResponse(
            **_document_to_dict(
                result
            )
        )

    except HTTPException:
        raise

    except ValueError as exc:
        _log_error(
            "DOCUMENT UPDATE VALIDATION ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        _log_error(
            "DOCUMENT UPDATE ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update document.",
        ) from exc


# ============================================================
# DELETE DOCUMENT
# ============================================================

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(
    document_id: str,
    current_user=Depends(
        require_permission(
            "document:delete",
        )
    ),
):
    """
    Delete/archive a document.
    """

    document_service = (
        get_document_service()
    )

    try:
        result = _call_service_method(
            document_service,
            [
                "delete_document",
                "remove_document",
                "archive_document",
            ],
            document_id=document_id,
        )

        if result is False:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        return None

    except HTTPException:
        raise

    except Exception as exc:
        _log_error(
            "DOCUMENT DELETE ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete document.",
        ) from exc


# ============================================================
# REINDEX DOCUMENT
# ============================================================

@router.post(
    "/{document_id}/reindex",
    response_model=DocumentIngestionResponse,
)
def reindex_document(
    document_id: str,
    current_user=Depends(
        require_permission(
            "document:upload",
        )
    ),
):
    """
    Re-process and re-index an existing document.
    """

    document_service = (
        get_document_service()
    )

    try:
        result = _call_service_method(
            document_service,
            [
                "reindex_document",
                "index_document",
                "rebuild_document_index",
            ],
            document_id=document_id,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        result = _to_dict(
            result
        )

        return DocumentIngestionResponse(
            success=True,
            document_id=str(
                result.get(
                    "document_id",
                    document_id,
                )
            ),
            filename=str(
                result.get(
                    "filename",
                    "",
                )
            ),
            status=str(
                result.get(
                    "status",
                    "INDEXED",
                )
            ),
            chunks_created=_safe_int(
                result.get(
                    "chunks_created",
                    result.get(
                        "chunk_count",
                        0,
                    ),
                )
            ),
            embeddings_created=_safe_int(
                result.get(
                    "embeddings_created",
                    result.get(
                        "chunk_count",
                        0,
                    ),
                )
            ),
            indexed=bool(
                result.get(
                    "indexed",
                    True,
                )
            ),
            message=str(
                result.get(
                    "message",
                    "Document re-indexed successfully.",
                )
            ),
            error=result.get(
                "error"
            ),
        )

    except HTTPException:
        raise

    except Exception as exc:
        _log_error(
            "DOCUMENT REINDEX ERROR",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to re-index document.",
        ) from exc


# ============================================================
# UPLOAD SERVICE HELPER
# ============================================================

async def _call_upload_service(
    service,
    **kwargs,
):
    """
    Call the document-service ingestion method.

    Supports both synchronous and asynchronous methods.

    The complete kwargs are passed to the service so the service
    can receive file_path, contents, filename, metadata, etc.
    """

    method_names = [
        "ingest_document",
        "upload_document",
        "process_document",
        "create_document",
    ]

    method = None

    for name in method_names:
        candidate = getattr(
            service,
            name,
            None,
        )

        if callable(candidate):
            method = candidate
            break

    if method is None:
        raise RuntimeError(
            "Document service does not implement a supported "
            "document ingestion method."
        )

    try:
        result = method(
            **kwargs
        )

    except TypeError as exc:
        # Give a useful error when the service signature does not
        # match the route.
        raise TypeError(
            "DocumentService ingestion method has an incompatible "
            f"signature. Method={method.__name__}. "
            f"Original error: {exc}"
        ) from exc

    if inspect.isawaitable(result):
        result = await result

    return _to_dict(
        result
    )


# ============================================================
# GENERIC SERVICE METHOD
# ============================================================

def _call_service_method(
    service,
    method_names: list[str],
    **kwargs,
):
    """
    Call the first available synchronous service method.
    """

    for name in method_names:
        method = getattr(
            service,
            name,
            None,
        )

        if callable(method):
            result = method(
                **kwargs
            )

            if inspect.isawaitable(result):
                raise RuntimeError(
                    f"Service method '{name}' returned an async "
                    "result but this endpoint is synchronous."
                )

            return result

    raise RuntimeError(
        "Document service method not found. "
        f"Tried: {', '.join(method_names)}"
    )


# ============================================================
# DOCUMENT LIST RESPONSE
# ============================================================

def _build_document_list_response(
    result,
) -> DocumentListResponse:
    """
    Normalize service list output into DocumentListResponse.
    """

    data = _to_dict(
        result
    )

    items = (
        data.get("items")
        or data.get("documents")
        or []
    )

    documents = []

    for item in items:
        try:
            documents.append(
                DocumentResponse(
                    **_document_to_dict(
                        item
                    )
                )
            )

        except Exception as exc:
            _log_error(
                "DOCUMENT RESPONSE NORMALIZATION ERROR",
                exc,
            )

            raise

    total = _safe_int(
        data.get(
            "total",
            len(documents),
        )
    )

    current_page = _safe_int(
        data.get(
            "page",
            1,
        )
    )

    if current_page <= 0:
        current_page = 1

    current_page_size = _safe_int(
        data.get(
            "page_size",
            20,
        )
    )

    if current_page_size <= 0:
        current_page_size = 20

    calculated_total_pages = (
        (
            total
            + current_page_size
            - 1
        )
        // current_page_size
    )

    total_pages = _safe_int(
        data.get(
            "total_pages",
            calculated_total_pages,
        )
    )

    return DocumentListResponse(
        items=documents,
        page=current_page,
        page_size=current_page_size,
        total=total,
        total_pages=total_pages,
    )


# ============================================================
# DOCUMENT NORMALIZATION
# ============================================================

def _document_to_dict(
    document,
) -> dict[str, Any]:
    """
    Convert SQLAlchemy/model/dict document into schema data.
    """

    data = _to_dict(
        document
    )

    document_id = data.get(
        "document_id",
        data.get(
            "id",
            "",
        ),
    )

    filename = data.get(
        "filename",
        data.get(
            "original_filename",
            "",
        ),
    )

    document_type = data.get(
        "document_type",
        "PDF",
    )

    category = data.get(
        "category",
        "GENERAL",
    )

    return {
        "document_id": str(
            document_id
            if document_id is not None
            else ""
        ),

        "filename": str(
            filename
            if filename is not None
            else ""
        ),

        "original_filename": data.get(
            "original_filename"
        ),

        "document_type": str(
            document_type
            if document_type is not None
            else "PDF"
        ).upper(),

        "category": str(
            category
            if category is not None
            else "GENERAL"
        ).upper(),

        "description": data.get(
            "description"
        ),

        "department": data.get(
            "department"
        ),

        "tags": data.get(
            "tags",
            [],
        ) or [],

        "file_size": _safe_int(
            data.get(
                "file_size",
                0,
            )
        ),

        "page_count": (
            _safe_int(
                data.get(
                    "page_count"
                )
            )
            if data.get(
                "page_count"
            ) is not None
            else None
        ),

        "chunk_count": _safe_int(
            data.get(
                "chunk_count",
                0,
            )
        ),

        "status": str(
            data.get(
                "status",
                "UPLOADED",
            )
        ).upper(),

        "is_sensitive": bool(
            data.get(
                "is_sensitive",
                False,
            )
        ),

        "uploaded_by": (
            str(
                data.get(
                    "uploaded_by"
                )
            )
            if data.get(
                "uploaded_by"
            )
            else None
        ),

        "created_at": data.get(
            "created_at"
        ),

        "updated_at": data.get(
            "updated_at"
        ),

        "indexed_at": data.get(
            "indexed_at"
        ),

        "error_message": data.get(
            "error_message"
        ),
    }


# ============================================================
# STATS HELPERS
# ============================================================

def _normalize_stats(
    data: dict[str, Any],
) -> dict[str, int]:
    """
    Normalize different possible stats-service responses.
    """

    return {
        "total_documents": _safe_int(
            data.get(
                "total_documents",
                data.get(
                    "total",
                    0,
                ),
            )
        ),

        "indexed_documents": _safe_int(
            data.get(
                "indexed_documents",
                data.get(
                    "indexed",
                    0,
                ),
            )
        ),

        "processing_documents": _safe_int(
            data.get(
                "processing_documents",
                data.get(
                    "processing",
                    0,
                ),
            )
        ),

        "failed_documents": _safe_int(
            data.get(
                "failed_documents",
                data.get(
                    "failed",
                    0,
                ),
            )
        ),

        "total_chunks": _safe_int(
            data.get(
                "total_chunks",
                data.get(
                    "chunks",
                    0,
                ),
            )
        ),
    }


def _calculate_stats_from_documents(
    result,
) -> dict[str, int]:
    """
    Calculate statistics from document list output.
    """

    data = _to_dict(
        result
    )

    items = (
        data.get("items")
        or data.get("documents")
        or []
    )

    total_documents = _safe_int(
        data.get(
            "total",
            len(items),
        )
    )

    indexed_documents = 0
    processing_documents = 0
    failed_documents = 0
    total_chunks = 0

    for item in items:
        document = _to_dict(
            item
        )

        document_status = str(
            document.get(
                "status",
                "",
            )
        ).upper()

        if document_status in {
            "INDEXED",
            "COMPLETED",
            "COMPLETE",
            "SUCCESS",
            "READY",
        }:
            indexed_documents += 1

        elif document_status in {
            "PROCESSING",
            "UPLOADING",
            "PENDING",
            "QUEUED",
        }:
            processing_documents += 1

        elif document_status in {
            "FAILED",
            "ERROR",
        }:
            failed_documents += 1

        total_chunks += _safe_int(
            document.get(
                "chunk_count",
                0,
            )
        )

    return {
        "total_documents": total_documents,
        "indexed_documents": indexed_documents,
        "processing_documents": processing_documents,
        "failed_documents": failed_documents,
        "total_chunks": total_chunks,
    }


# ============================================================
# GENERIC CONVERSION
# ============================================================

def _to_dict(
    value,
) -> dict[str, Any]:
    """
    Convert common Python/SQLAlchemy objects to dictionaries.
    """

    if value is None:
        return {}

    if isinstance(
        value,
        dict,
    ):
        return value

    # Pydantic v2
    if hasattr(
        value,
        "model_dump",
    ):
        try:
            result = value.model_dump()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # Pydantic v1
    if hasattr(
        value,
        "dict",
    ):
        try:
            result = value.dict()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # Custom to_dict()
    if hasattr(
        value,
        "to_dict",
    ):
        try:
            result = value.to_dict()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # SQLAlchemy model / normal object
    if hasattr(
        value,
        "__dict__",
    ):
        return {
            key: val
            for key, val in value.__dict__.items()
            if not key.startswith("_")
        }

    return {}


# ============================================================
# CURRENT USER ID
# ============================================================

def _get_user_id(
    user,
):
    """
    Safely extract user ID from the authenticated user.
    """

    if user is None:
        return None

    if isinstance(
        user,
        dict,
    ):
        return user.get(
            "id",
            user.get(
                "user_id"
            ),
        )

    return getattr(
        user,
        "id",
        getattr(
            user,
            "user_id",
            None,
        ),
    )


# ============================================================
# SAFE INTEGER
# ============================================================

def _safe_int(
    value,
) -> int:
    """
    Safely convert a value to int.
    """

    try:
        if value is None:
            return 0

        return int(
            value
        )

    except (
        TypeError,
        ValueError,
    ):
        return 0


# ============================================================
# ERROR LOGGING
# ============================================================

def _log_error(
    title: str,
    exc: Exception,
) -> None:
    """
    Print complete backend exception information.

    This makes future backend errors much easier to identify.
    """

    print()
    print("=" * 70)
    print(title)
    print("=" * 70)
    print(
        "ERROR TYPE:",
        type(exc).__name__,
    )
    print(
        "ERROR:",
        str(exc),
    )
    print("-" * 70)
    traceback.print_exc()
    print("=" * 70)
    print()