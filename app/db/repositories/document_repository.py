from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk


class DocumentRepository:
    """
    Database operations related to documents and document chunks.
    """

    def __init__(self, db: Session):
        self.db = db

    # ============================================================
    # DOCUMENT OPERATIONS
    # ============================================================

    def create_document(
        self,
        filename: str,
        document_type: str,
        file_path: Optional[str] = None,
        file_size: Optional[int] = None,
        uploaded_by: Optional[UUID] = None,
        checksum: Optional[str] = None,
    ) -> Document:
        """
        Create and persist a new document record.
        """

        document = Document(
            filename=filename,
            document_type=document_type,
            file_path=file_path,
            file_size=file_size,
            uploaded_by=uploaded_by,
            checksum=checksum,
            status="processing",
            chunk_count=0,
        )

        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)

        return document

    # ============================================================
    # GET DOCUMENT BY ID
    # ============================================================

    def get_by_id(
        self,
        document_id: UUID | str,
    ) -> Optional[Document]:
        """
        Get a document by UUID.
        """

        try:
            if isinstance(document_id, str):
                document_id = UUID(document_id)
        except (ValueError, TypeError):
            return None

        statement = (
            select(Document)
            .where(
                Document.id == document_id
            )
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # ============================================================
    # GET DOCUMENT BY FILENAME
    # ============================================================

    def get_by_filename(
        self,
        filename: str,
    ) -> Optional[Document]:
        """
        Find a document by filename.

        If duplicate filenames exist, return the newest one.
        """

        if not filename:
            return None

        statement = (
            select(Document)
            .where(
                Document.filename == filename
            )
            .order_by(
                Document.created_at.desc()
            )
            .limit(1)
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # ============================================================
    # GET DOCUMENT BY CHECKSUM
    # ============================================================

    def get_by_checksum(
        self,
        checksum: str,
    ) -> Optional[Document]:
        """
        Find an existing document using its checksum.

        Duplicate checksum records may already exist in the
        database. Therefore, this method intentionally does
        NOT use scalar_one_or_none(), which would raise
        MultipleResultsFound.

        The newest matching document is returned.
        """

        if not checksum:
            return None

        statement = (
            select(Document)
            .where(
                Document.checksum == checksum
            )
            .order_by(
                Document.created_at.desc()
            )
            .limit(1)
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # ============================================================
    # GET ALL DOCUMENTS
    # ============================================================

    def get_all_documents(self) -> list[Document]:
        """
        Return all documents ordered by newest first.
        """

        statement = (
            select(Document)
            .order_by(
                Document.created_at.desc()
            )
        )

        return list(
            self.db.execute(statement)
            .scalars()
            .all()
        )

    # ============================================================
    # GET DOCUMENTS BY STATUS
    # ============================================================

    def get_documents_by_status(
        self,
        status: str,
    ) -> list[Document]:
        """
        Return documents matching a processing status.
        """

        statement = (
            select(Document)
            .where(
                Document.status == status
            )
            .order_by(
                Document.created_at.desc()
            )
        )

        return list(
            self.db.execute(statement)
            .scalars()
            .all()
        )

    # ============================================================
    # UPDATE DOCUMENT STATUS
    # ============================================================

    def update_status(
        self,
        document: Document,
        status: str,
    ) -> Document:
        """
        Update document processing status.
        """

        document.status = status

        self.db.commit()
        self.db.refresh(document)

        return document

    # ============================================================
    # UPDATE CHUNK COUNT
    # ============================================================

    def update_chunk_count(
        self,
        document: Document,
        chunk_count: int,
    ) -> Document:
        """
        Update the number of chunks associated
        with a document.
        """

        document.chunk_count = chunk_count

        self.db.commit()
        self.db.refresh(document)

        return document

    # ============================================================
    # DELETE DOCUMENT
    # ============================================================

    def delete_document(
        self,
        document: Document,
    ) -> None:
        """
        Delete a document.

        Related chunks are expected to be deleted through
        the database relationship cascade configuration.
        """

        self.db.delete(document)
        self.db.commit()

    # ============================================================
    # DOCUMENT CHUNK OPERATIONS
    # ============================================================

    # ------------------------------------------------------------
    # CREATE SINGLE CHUNK
    # ------------------------------------------------------------

    def create_chunk(
        self,
        document_id: UUID,
        chunk_index: int,
        content: str,
        page_number: Optional[int] = None,
        source_reference: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> DocumentChunk:
        """
        Create and persist a single document chunk.
        """

        chunk = DocumentChunk(
            document_id=document_id,
            chunk_index=chunk_index,
            content=content,
            page_number=page_number,
            source_reference=source_reference,
            metadata=metadata or {},
        )

        self.db.add(chunk)
        self.db.commit()
        self.db.refresh(chunk)

        return chunk

    # ------------------------------------------------------------
    # CREATE MULTIPLE CHUNKS
    # ------------------------------------------------------------

    def create_chunks(
        self,
        document_id: UUID,
        chunks: list[dict],
    ) -> list[DocumentChunk]:
        """
        Create multiple document chunks in one transaction.

        Expected format:

        [
            {
                "chunk_index": 0,
                "content": "...",
                "page_number": 1,
                "source_reference": "document.pdf#page=1",
                "metadata": {}
            }
        ]
        """

        if not chunks:
            return []

        chunk_objects: list[DocumentChunk] = []

        for chunk_data in chunks:
            if not chunk_data.get("content"):
                continue

            chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk_data.get(
                    "chunk_index",
                    len(chunk_objects),
                ),
                content=chunk_data["content"],
                page_number=chunk_data.get(
                    "page_number"
                ),
                source_reference=chunk_data.get(
                    "source_reference"
                ),
                metadata=chunk_data.get(
                    "metadata",
                    {},
                ),
            )

            chunk_objects.append(chunk)

        if not chunk_objects:
            return []

        try:
            self.db.add_all(chunk_objects)
            self.db.commit()

            for chunk in chunk_objects:
                self.db.refresh(chunk)

            return chunk_objects

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # GET CHUNK BY ID
    # ============================================================

    def get_chunk_by_id(
        self,
        chunk_id: UUID | str,
    ) -> Optional[DocumentChunk]:
        """
        Get a specific document chunk by UUID.
        """

        try:
            if isinstance(chunk_id, str):
                chunk_id = UUID(chunk_id)
        except (ValueError, TypeError):
            return None

        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.id == chunk_id
            )
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # ============================================================
    # GET DOCUMENT CHUNKS
    # ============================================================

    def get_chunks(
        self,
        document_id: UUID | str,
    ) -> list[DocumentChunk]:
        """
        Get all chunks belonging to a document.
        """

        try:
            if isinstance(document_id, str):
                document_id = UUID(document_id)
        except (ValueError, TypeError):
            return []

        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.document_id == document_id
            )
            .order_by(
                DocumentChunk.chunk_index.asc()
            )
        )

        return list(
            self.db.execute(statement)
            .scalars()
            .all()
        )

    # ============================================================
    # DELETE DOCUMENT CHUNKS
    # ============================================================

    def delete_chunks(
        self,
        document_id: UUID | str,
    ) -> None:
        """
        Delete all chunks belonging to a document.
        """

        chunks = self.get_chunks(document_id)

        if not chunks:
            return

        try:
            for chunk in chunks:
                self.db.delete(chunk)

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise