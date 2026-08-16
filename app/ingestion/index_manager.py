from pathlib import Path
from typing import Any

from app.config import settings
from app.retrieval.faiss_store import FAISSVectorStore


class IndexManager:
    """
    Manages the FAISS vector index used by the RAG pipeline.

    Responsibilities:
    - Create a new index
    - Add document chunks
    - Search the index
    - Save/load the index
    - Rebuild the complete index
    - Remove the existing index
    """

    def __init__(
        self,
        index_path: str | None = None,
        metadata_path: str | None = None,
    ):
        self.index_path = Path(
            index_path or settings.FAISS_INDEX_PATH
        )

        self.metadata_path = Path(
            metadata_path or settings.FAISS_METADATA_PATH
        )

        self.vector_store = FAISSVectorStore(
            index_path=str(self.index_path),
            metadata_path=str(self.metadata_path),
        )

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def initialize(self) -> None:
        """
        Initialize the FAISS index.

        If a saved index exists, load it.
        Otherwise, create a new empty index.
        """

        loaded = self.vector_store.load()

        if not loaded:
            self.vector_store.initialize()

    # ============================================================
    # ADD DOCUMENT CHUNKS
    # ============================================================

    def add_chunks(
        self,
        chunks: list[dict[str, Any]],
        save: bool = True,
    ) -> list[int]:
        """
        Add document chunks to the FAISS index.

        Expected chunk format:

        {
            "document_id": "...",
            "chunk_id": "...",
            "chunk_index": 0,
            "content": "...",
            "source": "contract.pdf",
            "page": 1,
            "metadata": {}
        }
        """

        if not chunks:
            return []

        self._ensure_initialized()

        vector_ids = self.vector_store.add_documents(
            chunks
        )

        if save:
            self.vector_store.save()

        return vector_ids

    # ============================================================
    # SEARCH
    # ============================================================

    def search(
        self,
        query: str,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search the FAISS index for relevant document chunks.
        """

        self._ensure_initialized()

        return self.vector_store.search(
            query=query,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
        )

    # ============================================================
    # REBUILD
    # ============================================================

    def rebuild(
        self,
        chunks: list[dict[str, Any]],
    ) -> None:
        """
        Completely rebuild the FAISS index.

        This removes all existing vectors and creates
        a new index from the supplied chunks.
        """

        self.vector_store.rebuild(
            chunks
        )

    # ============================================================
    # SAVE
    # ============================================================

    def save(self) -> None:
        """
        Save the current FAISS index and metadata.
        """

        self.vector_store.save()

    # ============================================================
    # LOAD
    # ============================================================

    def load(self) -> bool:
        """
        Load an existing FAISS index.

        Returns:
            True if loaded successfully.
            False if no valid saved index exists.
        """

        return self.vector_store.load()

    # ============================================================
    # CLEAR
    # ============================================================

    def clear(self) -> None:
        """
        Clear the in-memory FAISS index.
        """

        self.vector_store.clear()

    # ============================================================
    # DELETE SAVED INDEX
    # ============================================================

    def delete_saved_index(self) -> None:
        """
        Delete the saved FAISS index and metadata files.
        """

        if self.index_path.exists():
            self.index_path.unlink()

        if self.metadata_path.exists():
            self.metadata_path.unlink()

        self.vector_store.clear()

    # ============================================================
    # INFORMATION
    # ============================================================

    def count(self) -> int:
        """
        Return the number of indexed vectors.
        """

        self._ensure_initialized()

        return self.vector_store.count()

    def is_empty(self) -> bool:
        """
        Check whether the index is empty.
        """

        return self.count() == 0

    def get_dimension(self) -> int:
        """
        Return the embedding dimension.
        """

        return self.vector_store.get_dimension()

    # ============================================================
    # INTERNAL
    # ============================================================

    def _ensure_initialized(self) -> None:
        """
        Make sure the vector store is initialized.
        """

        if self.vector_store.index is None:
            self.initialize()


# ================================================================
# SINGLETON INDEX MANAGER
# ================================================================

_index_manager: IndexManager | None = None


def get_index_manager() -> IndexManager:
    """
    Return a shared IndexManager instance.

    The same FAISS index is reused throughout the application.
    """

    global _index_manager

    if _index_manager is None:
        _index_manager = IndexManager()
        _index_manager.initialize()

    return _index_manager