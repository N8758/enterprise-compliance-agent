"""
Document service for the Enterprise Compliance Agent.

Responsibilities:
- Validate uploaded documents
- Save uploaded files
- Extract document text
- Chunk documents
- Generate embeddings through the index manager
- Update FAISS index
- Store document metadata in PostgreSQL
- List / get / delete documents
- Return document statistics
"""

from __future__ import annotations

import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Any
from uuid import UUID

from app.config import settings
from app.db.repositories.document_repository import DocumentRepository
from app.db.session import SessionLocal
from app.ingestion.chunker import chunk_text
from app.ingestion.index_manager import get_index_manager
from app.ingestion.loader import load_document
from app.ingestion.metadata import build_metadata


# ================================================================
# CONSTANTS
# ================================================================

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
}

MAX_FILE_SIZE = 20 * 1024 * 1024


# ================================================================
# DOCUMENT SERVICE
# ================================================================


class DocumentService:
    """
    Business logic for document ingestion and management.
    """

    def __init__(
        self,
        document_repository: DocumentRepository | None = None,
        index_manager: Any | None = None,
        db: Any | None = None,
    ) -> None:

        self._owns_db = db is None

        self.db = (
            db
            if db is not None
            else SessionLocal()
        )

        self.document_repository = (
            document_repository
            if document_repository is not None
            else DocumentRepository(self.db)
        )

        self.index_manager = (
            index_manager
            if index_manager is not None
            else get_index_manager()
        )

        self.upload_directory = (
            self._get_upload_directory()
        )

        self.upload_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    # ============================================================
    # CLOSE
    # ============================================================

    def close(self) -> None:
        """
        Close the database session if this service owns it.
        """

        if (
            self._owns_db
            and self.db is not None
        ):
            try:
                self.db.close()
            except Exception:
                pass

    # ============================================================
    # INGEST DOCUMENT
    # ============================================================

    def ingest_document(
        self,
        file_path: str | Path | None = None,
        user_id: str | UUID | None = None,
        document_name: str | None = None,
        document_id: str | None = None,
        filename: str | None = None,
        contents: bytes | None = None,
        content_type: str | None = None,
        category: str | None = None,
        description: str | None = None,
        department: str | None = None,
        is_sensitive: bool = False,
    ) -> dict[str, Any]:
        """
        Ingest a document.

        Supports both:

        1. Existing file path:
           ingest_document(file_path="...")

        2. Uploaded bytes:
           ingest_document(
               contents=file_bytes,
               filename="file.pdf"
           )
        """

        final_document_id = (
            document_id
            or str(uuid.uuid4())
        )

        # --------------------------------------------------------
        # Determine filename
        # --------------------------------------------------------

        final_name = (
            filename
            or document_name
            or (
                Path(file_path).name
                if file_path
                else "document"
            )
        )

        final_name = self._safe_filename(
            final_name
        )

        # --------------------------------------------------------
        # Save uploaded bytes
        # --------------------------------------------------------

        if contents is not None:

            document_directory = (
                self.upload_directory
                / final_document_id
            )

            document_directory.mkdir(
                parents=True,
                exist_ok=True,
            )

            source_path = (
                document_directory
                / final_name
            )

            source_path.write_bytes(
                contents
            )

        # --------------------------------------------------------
        # Existing file
        # --------------------------------------------------------

        else:

            if file_path is None:
                raise ValueError(
                    "Document file is required."
                )

            original_path = Path(
                file_path
            )

            self._validate_file(
                original_path
            )

            source_path = self._store_file(
                original_path,
                final_document_id,
                final_name,
            )

        # --------------------------------------------------------
        # Validate stored file
        # --------------------------------------------------------

        self._validate_file(
            source_path
        )

        # --------------------------------------------------------
        # Calculate checksum
        # --------------------------------------------------------

        original_hash = (
            self._file_hash(
                source_path
            )
        )

        # --------------------------------------------------------
        # Prevent duplicate documents
        # --------------------------------------------------------

        existing_document = (
            self.document_repository
            .get_by_checksum(
                original_hash
            )
        )

        if existing_document is not None:

            return {
                "success": True,
                "duplicate": True,
                "document_id": str(
                    existing_document.id
                ),
                "filename": (
                    existing_document.filename
                ),
                "document_name": (
                    existing_document.filename
                ),
                "file_type": (
                    Path(
                        existing_document.filename
                    )
                    .suffix
                    .lower()
                ),
                "file_size": (
                    existing_document.file_size
                ),
                "chunk_count": (
                    existing_document.chunk_count
                    or 0
                ),
                "chunks_created": (
                    existing_document.chunk_count
                    or 0
                ),
                "embeddings_created": (
                    existing_document.chunk_count
                    or 0
                ),
                "indexed": True,
                "status": (
                    str(
                        existing_document.status
                    ).upper()
                    if existing_document.status
                    else "INDEXED"
                ),
                "message": (
                    "Document already exists."
                ),
                "category": category,
                "description": description,
                "department": department,
                "is_sensitive": is_sensitive,
            }

        # --------------------------------------------------------
        # Extract document text
        # --------------------------------------------------------

        loaded = load_document(
            str(source_path)
        )

        text, loader_metadata = (
            self._normalize_loaded_document(
                loaded
            )
        )

        if not text.strip():
            raise ValueError(
                "No text could be extracted from "
                "the uploaded document."
            )

        # --------------------------------------------------------
        # Create chunks
        # --------------------------------------------------------

        chunks = self._create_chunks(
            text=text,
            document_id=final_document_id,
            document_name=final_name,
            source_path=str(source_path),
            loader_metadata=loader_metadata,
        )

        if not chunks:
            raise ValueError(
                "Document produced no usable chunks."
            )

        # --------------------------------------------------------
        # Update FAISS index
        # --------------------------------------------------------

        try:

            index_result = (
                self._update_index(
                    chunks
                )
            )

        except Exception as exc:

            raise RuntimeError(
                "Failed to index document chunks: "
                f"{exc}"
            ) from exc

        # --------------------------------------------------------
        # Convert uploader UUID
        # --------------------------------------------------------

        uploaded_by = (
            self._to_uuid(
                user_id
            )
        )

        # --------------------------------------------------------
        # Determine document type
        # --------------------------------------------------------

        document_type = (
            Path(final_name)
            .suffix
            .lower()
            .replace(
                ".",
                "",
            )
            .upper()
        )

        # --------------------------------------------------------
        # Create database document
        # --------------------------------------------------------

        try:

            document = (
                self.document_repository
                .create_document(
                    filename=final_name,
                    document_type=document_type,
                    file_path=str(
                        source_path
                    ),
                    file_size=source_path.stat().st_size,
                    uploaded_by=uploaded_by,
                    checksum=original_hash,
                )
            )

        except Exception as exc:

            raise RuntimeError(
                "Failed to save document "
                "metadata to database: "
                f"{exc}"
            ) from exc

        # --------------------------------------------------------
        # Update chunk count
        # --------------------------------------------------------

        try:

            self.document_repository.update_chunk_count(
                document,
                len(chunks),
            )

        except Exception as exc:

            try:
                self.document_repository.update_status(
                    document,
                    "failed",
                )
            except Exception:
                pass

            raise RuntimeError(
                "Failed to update document "
                "chunk count: "
                f"{exc}"
            ) from exc

        # --------------------------------------------------------
        # Save database chunks
        # --------------------------------------------------------

        db_chunks: list[dict[str, Any]] = []

        for chunk in chunks:

            metadata = dict(
                chunk.get(
                    "metadata",
                    {},
                )
                or {}
            )

            db_chunks.append(
                {
                    "chunk_index": int(
                        chunk.get(
                            "chunk_index",
                            0,
                        )
                    ),
                    "content": str(
                        chunk.get(
                            "content",
                            "",
                        )
                    ),
                    "source_reference": (
                        chunk.get(
                            "source"
                        )
                    ),
                    "page_number": (
                        metadata.get(
                            "page_number"
                        )
                    ),
                    "metadata": metadata,
                }
            )

        try:

            self.document_repository.create_chunks(
                document_id=document.id,
                chunks=db_chunks,
            )

            self.document_repository.update_status(
                document,
                "indexed",
            )

        except Exception as exc:

            try:
                self.document_repository.update_status(
                    document,
                    "failed",
                )
            except Exception:
                pass

            raise RuntimeError(
                "Failed to save document chunks: "
                f"{exc}"
            ) from exc

        # --------------------------------------------------------
        # Response
        # --------------------------------------------------------

        return {
            "success": True,
            "duplicate": False,
            "document_id": str(
                document.id
            ),
            "filename": final_name,
            "document_name": final_name,
            "file_type": (
                Path(final_name)
                .suffix
                .lower()
            ),
            "file_size": source_path.stat().st_size,
            "chunk_count": len(chunks),
            "chunks_created": len(chunks),
            "embeddings_created": len(chunks),
            "indexed": True,
            "index_result": index_result,
            "status": "INDEXED",
            "message": (
                "Document uploaded and indexed successfully."
            ),
            "category": category,
            "description": description,
            "department": department,
            "is_sensitive": is_sensitive,
        }

    # ============================================================
    # CREATE CHUNKS
    # ============================================================

    def _create_chunks(
        self,
        text: str,
        document_id: str,
        document_name: str,
        source_path: str,
        loader_metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Split document text into RAG chunks.
        """

        loader_metadata = (
            loader_metadata
            or {}
        )

        # --------------------------------------------------------
        # Call chunker
        # --------------------------------------------------------

        try:

            raw_chunks = chunk_text(
                text
            )

        except TypeError:

            raw_chunks = chunk_text(
                text=text
            )

        if raw_chunks is None:
            return []

        chunks: list[dict[str, Any]] = []

        # --------------------------------------------------------
        # Normalize chunks
        # --------------------------------------------------------

        for index, chunk in enumerate(
            raw_chunks
        ):

            chunk_metadata: dict[str, Any] = {}

            # ----------------------------------------------------
            # String chunk
            # ----------------------------------------------------

            if isinstance(
                chunk,
                str,
            ):

                content = chunk

            # ----------------------------------------------------
            # Dictionary chunk
            # ----------------------------------------------------

            elif isinstance(
                chunk,
                dict,
            ):

                content = str(
                    chunk.get(
                        "content",
                        chunk.get(
                            "text",
                            "",
                        ),
                    )
                    or ""
                )

                raw_metadata = chunk.get(
                    "metadata",
                    {},
                )

                if isinstance(
                    raw_metadata,
                    dict,
                ):
                    chunk_metadata = dict(
                        raw_metadata
                    )

            # ----------------------------------------------------
            # LangChain-style document
            # ----------------------------------------------------

            else:

                content = str(
                    getattr(
                        chunk,
                        "page_content",
                        getattr(
                            chunk,
                            "content",
                            str(chunk),
                        ),
                    )
                    or ""
                )

                raw_metadata = getattr(
                    chunk,
                    "metadata",
                    {},
                )

                if isinstance(
                    raw_metadata,
                    dict,
                ):
                    chunk_metadata = dict(
                        raw_metadata
                    )

            content = content.strip()

            if not content:
                continue

            # ----------------------------------------------------
            # Chunk ID
            # ----------------------------------------------------

            chunk_id = (
                f"{document_id}_chunk_{index}"
            )

            # ----------------------------------------------------
            # Metadata
            # ----------------------------------------------------

            combined_metadata = {
                **loader_metadata,
                **chunk_metadata,
            }

            metadata = build_metadata(
                document_name=document_name,
                document_id=document_id,
                source=source_path,
                chunk_id=chunk_id,
                chunk_index=index,
                extra_metadata=combined_metadata,
            )

            # ----------------------------------------------------
            # Chunk object
            # ----------------------------------------------------

            chunks.append(
                {
                    "document_id": document_id,
                    "document_name": document_name,
                    "chunk_id": chunk_id,
                    "chunk_index": index,
                    "content": content,
                    "text": content,
                    "source": source_path,
                    "page": metadata.get(
                        "page_number"
                    ),
                    "metadata": metadata,
                }
            )

        return chunks

    # ============================================================
    # UPDATE INDEX
    # ============================================================

    def _update_index(
        self,
        chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Add chunks to FAISS.

        Supports both:
            IndexManager.add_chunks()
            IndexManager.add_documents()
        """

        if not chunks:
            return {
                "success": True,
                "vector_ids": [],
                "count": 0,
            }

        manager = self.index_manager

        # --------------------------------------------------------
        # Current IndexManager implementation
        # --------------------------------------------------------

        if hasattr(
            manager,
            "add_chunks",
        ):

            result = manager.add_chunks(
                chunks
            )

            if isinstance(
                result,
                dict,
            ):
                return result

            return {
                "success": True,
                "vector_ids": result,
                "count": len(chunks),
            }

        # --------------------------------------------------------
        # Alternative implementation
        # --------------------------------------------------------

        if hasattr(
            manager,
            "add_documents",
        ):

            result = manager.add_documents(
                chunks
            )

            if isinstance(
                result,
                dict,
            ):
                return result

            return {
                "success": True,
                "vector_ids": result,
                "count": len(chunks),
            }

        raise AttributeError(
            "Index manager must implement "
            "add_chunks() or add_documents()."
        )

    # ============================================================
    # LIST DOCUMENTS
    # ============================================================

    def list_documents(
        self,
        page: int = 1,
        page_size: int = 20,
        category: str | None = None,
        department: str | None = None,
        status: str | None = None,
        search: str | None = None,
        user_id: str | UUID | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        """
        Return paginated documents.

        Compatible with routes that use:

            page
            page_size
            category
            department
            status
            search
            user_id

        Also supports the older:

            limit
            offset

        interface.
        """

        # --------------------------------------------------------
        # Backward compatibility
        # --------------------------------------------------------

        if limit is not None:
            page_size = limit

        if offset is not None:

            page = (
                max(
                    int(offset),
                    0,
                )
                // max(
                    int(page_size),
                    1,
                )
            ) + 1

        # --------------------------------------------------------
        # Pagination validation
        # --------------------------------------------------------

        try:
            page = int(page)
        except (
            TypeError,
            ValueError,
        ):
            page = 1

        try:
            page_size = int(page_size)
        except (
            TypeError,
            ValueError,
        ):
            page_size = 20

        page = max(
            page,
            1,
        )

        page_size = max(
            min(
                page_size,
                100,
            ),
            1,
        )

        # --------------------------------------------------------
        # Load documents
        # --------------------------------------------------------

        documents = list(
            self.document_repository
            .get_all_documents()
        )

        # --------------------------------------------------------
        # User filter
        # --------------------------------------------------------

        requested_user_id = self._to_uuid(
            user_id
        )

        if requested_user_id is not None:

            filtered_documents = []

            for document in documents:

                document_user_id = (
                    getattr(
                        document,
                        "uploaded_by",
                        None,
                    )
                )

                if (
                    document_user_id
                    == requested_user_id
                ):
                    filtered_documents.append(
                        document
                    )

            documents = filtered_documents

        # --------------------------------------------------------
        # Category filter
        # --------------------------------------------------------

        if category:

            category_value = (
                str(category)
                .strip()
                .lower()
            )

            documents = [
                document
                for document in documents
                if (
                    str(
                        getattr(
                            document,
                            "category",
                            "",
                        )
                    )
                    .strip()
                    .lower()
                    == category_value
                )
            ]

        # --------------------------------------------------------
        # Department filter
        # --------------------------------------------------------

        if department:

            department_value = (
                str(department)
                .strip()
                .lower()
            )

            documents = [
                document
                for document in documents
                if (
                    str(
                        getattr(
                            document,
                            "department",
                            "",
                        )
                    )
                    .strip()
                    .lower()
                    == department_value
                )
            ]

        # --------------------------------------------------------
        # Status filter
        # --------------------------------------------------------

        if status:

            status_value = (
                str(status)
                .strip()
                .lower()
            )

            documents = [
                document
                for document in documents
                if (
                    str(
                        getattr(
                            document,
                            "status",
                            "",
                        )
                    )
                    .strip()
                    .lower()
                    == status_value
                )
            ]

        # --------------------------------------------------------
        # Search
        # --------------------------------------------------------

        if search:

            search_value = (
                str(search)
                .strip()
                .lower()
            )

            if search_value:

                filtered_documents = []

                for document in documents:

                    filename_value = str(
                        getattr(
                            document,
                            "filename",
                            "",
                        )
                    ).lower()

                    description_value = str(
                        getattr(
                            document,
                            "description",
                            "",
                        )
                    ).lower()

                    if (
                        search_value
                        in filename_value
                        or search_value
                        in description_value
                    ):
                        filtered_documents.append(
                            document
                        )

                documents = (
                    filtered_documents
                )

        # --------------------------------------------------------
        # Total
        # --------------------------------------------------------

        total = len(
            documents
        )

        # --------------------------------------------------------
        # Pagination
        # --------------------------------------------------------

        offset_value = (
            (page - 1)
            * page_size
        )

        items = documents[
            offset_value:
            offset_value + page_size
        ]

        # --------------------------------------------------------
        # Total pages
        # --------------------------------------------------------

        total_pages = (
            (
                total
                + page_size
                - 1
            )
            // page_size
            if total > 0
            else 0
        )

        # --------------------------------------------------------
        # Return
        # --------------------------------------------------------

        return {
            "items": items,
            "documents": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
        }

    # ============================================================
    # DOCUMENT STATISTICS
    # ============================================================

    def get_document_stats(
        self,
        user_id: str | UUID | None = None,
    ) -> dict[str, Any]:
        """
        Return document statistics.
        """

        documents = list(
            self.document_repository
            .get_all_documents()
        )

        # --------------------------------------------------------
        # Optional user filter
        # --------------------------------------------------------

        requested_user_id = self._to_uuid(
            user_id
        )

        if requested_user_id is not None:

            documents = [
                document
                for document in documents
                if getattr(
                    document,
                    "uploaded_by",
                    None,
                )
                == requested_user_id
            ]

        # --------------------------------------------------------
        # Counts
        # --------------------------------------------------------

        total_documents = len(
            documents
        )

        indexed_documents = 0
        processing_documents = 0
        failed_documents = 0

        total_chunks = 0

        for document in documents:

            document_status = (
                str(
                    getattr(
                        document,
                        "status",
                        "",
                    )
                )
                .strip()
                .lower()
            )

            if document_status == "indexed":
                indexed_documents += 1

            elif document_status == "processing":
                processing_documents += 1

            elif document_status == "failed":
                failed_documents += 1

            total_chunks += int(
                getattr(
                    document,
                    "chunk_count",
                    0,
                )
                or 0
            )

        return {
            "total_documents": (
                total_documents
            ),
            "indexed_documents": (
                indexed_documents
            ),
            "processing_documents": (
                processing_documents
            ),
            "failed_documents": (
                failed_documents
            ),
            "total_chunks": (
                total_chunks
            ),
        }

    # ============================================================
    # GET DOCUMENT
    # ============================================================

    def get_document(
        self,
        document_id: str | UUID,
    ) -> Any:
        """
        Get one document by UUID.
        """

        document_uuid = self._to_uuid(
            document_id
        )

        if document_uuid is None:
            return None

        return (
            self.document_repository
            .get_by_id(
                document_uuid
            )
        )

    # ============================================================
    # GET DOCUMENT CHUNKS
    # ============================================================

    def get_document_chunks(
        self,
        document_id: str | UUID,
    ) -> list[Any]:
        """
        Return chunks belonging to a document.
        """

        document_uuid = self._to_uuid(
            document_id
        )

        if document_uuid is None:
            return []

        return (
            self.document_repository
            .get_chunks(
                document_uuid
            )
        )

    # ============================================================
    # DELETE DOCUMENT
    # ============================================================

    def delete_document(
        self,
        document_id: str | UUID,
    ) -> dict[str, Any]:
        """
        Delete document database record and local files.
        """

        document_uuid = self._to_uuid(
            document_id
        )

        if document_uuid is None:

            raise ValueError(
                "Invalid document ID."
            )

        document = (
            self.document_repository
            .get_by_id(
                document_uuid
            )
        )

        if document is None:

            return {
                "success": False,
                "document_id": str(
                    document_id
                ),
                "status": "NOT_FOUND",
                "message": "Document not found.",
            }

        # --------------------------------------------------------
        # Delete database record
        # --------------------------------------------------------

        self.document_repository.delete_document(
            document
        )

        # --------------------------------------------------------
        # Delete stored file directory
        # --------------------------------------------------------

        directory = (
            self.upload_directory
            / str(document_uuid)
        )

        if directory.exists():

            try:
                shutil.rmtree(
                    directory
                )
            except Exception:
                pass

        # --------------------------------------------------------
        # Tell index manager if supported
        # --------------------------------------------------------

        manager = self.index_manager

        if hasattr(
            manager,
            "delete_document",
        ):

            try:

                manager.delete_document(
                    str(document_uuid)
                )

            except Exception:
                pass

        return {
            "success": True,
            "document_id": str(
                document_uuid
            ),
            "status": "DELETED",
            "message": (
                "Document deleted successfully."
            ),
        }

    # ============================================================
    # STORE FILE
    # ============================================================

    def _store_file(
        self,
        source_path: Path,
        document_id: str,
        document_name: str,
    ) -> Path:
        """
        Copy uploaded file into the application
        document storage directory.
        """

        directory = (
            self.upload_directory
            / document_id
        )

        directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        destination = (
            directory
            / self._safe_filename(
                document_name
            )
        )

        shutil.copy2(
            source_path,
            destination,
        )

        return destination

    # ============================================================
    # VALIDATE FILE
    # ============================================================

    @staticmethod
    def _validate_file(
        path: Path,
    ) -> None:
        """
        Validate document path, extension and size.
        """

        if not path.exists():

            raise FileNotFoundError(
                f"Document not found: {path}"
            )

        if not path.is_file():

            raise ValueError(
                "Uploaded document is not a file."
            )

        extension = (
            path.suffix.lower()
        )

        if extension not in ALLOWED_EXTENSIONS:

            raise ValueError(
                "Unsupported document type. "
                "Allowed types: "
                + ", ".join(
                    sorted(
                        ALLOWED_EXTENSIONS
                    )
                )
            )

        size = path.stat().st_size

        if size <= 0:

            raise ValueError(
                "Uploaded document is empty."
            )

        if size > MAX_FILE_SIZE:

            raise ValueError(
                "Document exceeds the maximum "
                "allowed size of 20 MB."
            )

    # ============================================================
    # NORMALIZE LOADED DOCUMENT
    # ============================================================

    @staticmethod
    def _normalize_loaded_document(
        loaded: Any,
    ) -> tuple[str, dict[str, Any]]:
        """
        Normalize different loader return formats.
        """

        # --------------------------------------------------------
        # Plain string
        # --------------------------------------------------------

        if isinstance(
            loaded,
            str,
        ):

            return (
                loaded,
                {},
            )

        # --------------------------------------------------------
        # Dictionary
        # --------------------------------------------------------

        if isinstance(
            loaded,
            dict,
        ):

            text = str(
                loaded.get(
                    "text",
                    loaded.get(
                        "content",
                        "",
                    ),
                )
                or ""
            )

            metadata = loaded.get(
                "metadata",
                {},
            )

            if not isinstance(
                metadata,
                dict,
            ):
                metadata = {}

            return (
                text,
                dict(metadata),
            )

        # --------------------------------------------------------
        # List
        # --------------------------------------------------------

        if isinstance(
            loaded,
            list,
        ):

            text_parts: list[str] = []
            metadata: dict[str, Any] = {}

            for item in loaded:

                if isinstance(
                    item,
                    str,
                ):

                    if item.strip():
                        text_parts.append(
                            item
                        )

                    continue

                if isinstance(
                    item,
                    dict,
                ):

                    item_text = str(
                        item.get(
                            "text",
                            item.get(
                                "content",
                                "",
                            ),
                        )
                        or ""
                    )

                    if item_text.strip():
                        text_parts.append(
                            item_text
                        )

                    item_metadata = item.get(
                        "metadata",
                        {},
                    )

                    if isinstance(
                        item_metadata,
                        dict,
                    ):
                        metadata.update(
                            item_metadata
                        )

                    continue

                page_content = getattr(
                    item,
                    "page_content",
                    None,
                )

                if page_content:
                    text_parts.append(
                        str(
                            page_content
                        )
                    )

                item_metadata = getattr(
                    item,
                    "metadata",
                    None,
                )

                if isinstance(
                    item_metadata,
                    dict,
                ):
                    metadata.update(
                        item_metadata
                    )

            return (
                "\n\n".join(
                    text_parts
                ),
                metadata,
            )

        # --------------------------------------------------------
        # LangChain Document-like object
        # --------------------------------------------------------

        page_content = getattr(
            loaded,
            "page_content",
            None,
        )

        if page_content is not None:

            metadata = getattr(
                loaded,
                "metadata",
                {},
            )

            if not isinstance(
                metadata,
                dict,
            ):
                metadata = {}

            return (
                str(page_content),
                dict(metadata),
            )

        # --------------------------------------------------------
        # Last resort
        # --------------------------------------------------------

        return (
            str(loaded),
            {},
        )

    # ============================================================
    # UPLOAD DIRECTORY
    # ============================================================

    @staticmethod
    def _get_upload_directory() -> Path:
        """
        Get configured document upload directory.
        """

        upload_dir = getattr(
            settings,
            "UPLOAD_DIR",
            None,
        )

        if upload_dir:

            return Path(
                str(upload_dir)
            )

        return (
            Path("data")
            / "documents"
        )

    # ============================================================
    # SAFE FILENAME
    # ============================================================

    @staticmethod
    def _safe_filename(
        filename: str,
    ) -> str:
        """
        Prevent path traversal and unsafe filename characters.
        """

        filename = Path(
            str(filename)
        ).name

        safe_characters = {
            ".",
            "-",
            "_",
            " ",
        }

        safe = "".join(
            character
            for character in filename
            if (
                character.isalnum()
                or character in safe_characters
            )
        ).strip()

        return (
            safe
            or "document"
        )

    # ============================================================
    # FILE HASH
    # ============================================================

    @staticmethod
    def _file_hash(
        path: Path,
    ) -> str:
        """
        Calculate SHA-256 checksum.
        """

        hash_object = hashlib.sha256()

        with path.open(
            "rb"
        ) as file:

            while True:

                block = file.read(
                    1024 * 1024
                )

                if not block:
                    break

                hash_object.update(
                    block
                )

        return hash_object.hexdigest()

    # ============================================================
    # UUID CONVERSION
    # ============================================================

    @staticmethod
    def _to_uuid(
        value: str | UUID | None,
    ) -> UUID | None:
        """
        Safely convert a value into UUID.
        """

        if value is None:
            return None

        if isinstance(
            value,
            UUID,
        ):
            return value

        try:

            return UUID(
                str(value)
            )

        except (
            ValueError,
            TypeError,
        ):

            return None


# ================================================================
# SHARED SERVICE
# ================================================================

_document_service: DocumentService | None = None


def get_document_service() -> DocumentService:
    """
    Return shared DocumentService instance.
    """

    global _document_service

    if _document_service is None:

        _document_service = (
            DocumentService()
        )

    return _document_service


# ================================================================
# CONVENIENCE FUNCTION
# ================================================================

def ingest_document(
    file_path: str | Path,
    user_id: str | UUID | None = None,
    document_name: str | None = None,
) -> dict[str, Any]:
    """
    Convenience wrapper around DocumentService.
    """

    return (
        get_document_service()
        .ingest_document(
            file_path=file_path,
            user_id=user_id,
            document_name=document_name,
        )
    )