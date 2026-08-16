from pathlib import Path
from typing import Any, Optional

import faiss
import numpy as np

from app.config import settings
from app.ingestion.embeddings import get_embedding_service


class FAISSVectorStore:
    """
    FAISS-based vector store for document chunk retrieval.

    FAISS stores embeddings and performs similarity search.

    Document metadata/content are stored separately in JSON.
    UUID and other non-JSON values are converted safely to strings.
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

        self.embedding_service = get_embedding_service()

        self.index: Optional[faiss.Index] = None

        self.metadata: list[dict[str, Any]] = []

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def _create_index(self) -> faiss.Index:
        """
        Create a FAISS inner-product index.

        Embeddings are normalized, so inner product is
        equivalent to cosine similarity.
        """

        dimension = self.embedding_service.get_dimension()

        return faiss.IndexIDMap2(
            faiss.IndexFlatIP(dimension)
        )

    def initialize(self) -> None:
        """
        Initialize an empty FAISS index.
        """

        self.index = self._create_index()
        self.metadata = []

    def _ensure_initialized(self) -> None:
        """
        Make sure the FAISS index exists.
        """

        if self.index is None:
            self.initialize()

    # ============================================================
    # ADD DOCUMENTS
    # ============================================================

    def add_documents(
        self,
        documents: list[dict[str, Any]],
    ) -> list[int]:
        """
        Add document chunks to the FAISS index.

        Expected input:

        [
            {
                "content": "contract text...",
                "document_id": UUID or str,
                "chunk_id": UUID or str,
                "source": "contract.pdf",
                "page": 12,
                "chunk_index": 0,
                "metadata": {}
            }
        ]

        Returns:
            List of FAISS vector IDs.
        """

        if not documents:
            return []

        self._ensure_initialized()

        # --------------------------------------------------------
        # Keep only documents containing actual text.
        # --------------------------------------------------------

        valid_documents = [
            document
            for document in documents
            if document.get("content")
            and str(document.get("content")).strip()
        ]

        if not valid_documents:
            return []

        # --------------------------------------------------------
        # Extract text for embedding.
        # --------------------------------------------------------

        texts = [
            str(document["content"]).strip()
            for document in valid_documents
        ]

        # --------------------------------------------------------
        # Generate embeddings.
        # --------------------------------------------------------

        embeddings = self.embedding_service.embed_documents(
            texts
        )

        # --------------------------------------------------------
        # Safety check.
        # Number of embeddings must equal number of documents.
        # --------------------------------------------------------

        if len(embeddings) != len(valid_documents):
            raise ValueError(
                "Number of embeddings does not match "
                "number of documents."
            )

        # --------------------------------------------------------
        # Generate unique FAISS IDs.
        # --------------------------------------------------------

        start_id = len(self.metadata)

        vector_ids = np.arange(
            start_id,
            start_id + len(valid_documents),
            dtype=np.int64,
        )

        # --------------------------------------------------------
        # Add vectors to FAISS.
        # --------------------------------------------------------

        self.index.add_with_ids(
            embeddings,
            vector_ids,
        )

        # --------------------------------------------------------
        # Store JSON-safe metadata.
        #
        # IMPORTANT:
        # UUID objects are converted to strings.
        # --------------------------------------------------------

        for document in valid_documents:

            document_id = document.get(
                "document_id"
            )

            chunk_id = document.get(
                "chunk_id"
            )

            metadata_value = document.get(
                "metadata",
                {},
            )

            if metadata_value is None:
                metadata_value = {}

            metadata = {
                "document_id": (
                    str(document_id)
                    if document_id is not None
                    else None
                ),
                "chunk_id": (
                    str(chunk_id)
                    if chunk_id is not None
                    else None
                ),
                "chunk_index": document.get(
                    "chunk_index"
                ),
                "source": document.get(
                    "source"
                ),
                "page": document.get(
                    "page"
                ),
                "content": str(
                    document.get(
                        "content",
                        "",
                    )
                ),
                "metadata": metadata_value,
            }

            self.metadata.append(
                metadata
            )

        return vector_ids.tolist()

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
        Search the FAISS index using a natural-language query.

        Returns:
            Matching document chunks with similarity scores.
        """

        self._ensure_initialized()

        if self.index.ntotal == 0:
            return []

        if not query or not query.strip():
            return []

        # --------------------------------------------------------
        # Create query embedding.
        # --------------------------------------------------------

        query_embedding = (
            self.embedding_service.embed_query(
                query
            )
        )

        query_vector = np.expand_dims(
            query_embedding,
            axis=0,
        )

        # --------------------------------------------------------
        # Determine number of results.
        # --------------------------------------------------------

        k = (
            top_k
            if top_k is not None
            else settings.TOP_K
        )

        k = max(
            1,
            min(
                k,
                self.index.ntotal,
            ),
        )

        # --------------------------------------------------------
        # Search FAISS.
        # --------------------------------------------------------

        scores, vector_ids = self.index.search(
            query_vector,
            k,
        )

        threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.SIMILARITY_THRESHOLD
        )

        results: list[dict[str, Any]] = []

        # --------------------------------------------------------
        # Convert FAISS results to application results.
        # --------------------------------------------------------

        for score, vector_id in zip(
            scores[0],
            vector_ids[0],
        ):

            if vector_id < 0:
                continue

            if vector_id >= len(
                self.metadata
            ):
                continue

            score = float(
                score
            )

            if score < threshold:
                continue

            metadata = self.metadata[
                vector_id
            ]

            results.append(
                {
                    "vector_id": int(
                        vector_id
                    ),
                    "score": score,
                    "content": metadata.get(
                        "content",
                        "",
                    ),
                    "source": metadata.get(
                        "source"
                    ),
                    "page": metadata.get(
                        "page"
                    ),
                    "document_id": metadata.get(
                        "document_id"
                    ),
                    "chunk_id": metadata.get(
                        "chunk_id"
                    ),
                    "chunk_index": metadata.get(
                        "chunk_index"
                    ),
                    "metadata": metadata.get(
                        "metadata",
                        {},
                    ),
                }
            )

        return results

    # ============================================================
    # SAVE
    # ============================================================

    def save(self) -> None:
        """
        Save the FAISS index and metadata to disk.

        default=str ensures UUID and other non-JSON-native
        values do not cause JSON serialization errors.
        """

        self._ensure_initialized()

        # --------------------------------------------------------
        # Create parent directories.
        # --------------------------------------------------------

        self.index_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.metadata_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # --------------------------------------------------------
        # Save FAISS index.
        # --------------------------------------------------------

        faiss.write_index(
            self.index,
            str(
                self.index_path
            ),
        )

        # --------------------------------------------------------
        # Save metadata.
        # --------------------------------------------------------

        import json

        with open(
            self.metadata_path,
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.metadata,
                file,
                ensure_ascii=False,
                indent=2,
                default=str,
            )

    # ============================================================
    # LOAD
    # ============================================================

    def load(self) -> bool:
        """
        Load an existing FAISS index and metadata.

        Returns:
            True if successfully loaded.
            False if no valid saved index exists.
        """

        if not self.index_path.exists():
            return False

        if not self.metadata_path.exists():
            return False

        import json

        try:

            self.index = faiss.read_index(
                str(
                    self.index_path
                )
            )

            with open(
                self.metadata_path,
                "r",
                encoding="utf-8",
            ) as file:

                loaded_metadata = json.load(
                    file
                )

            if not isinstance(
                loaded_metadata,
                list,
            ):
                raise ValueError(
                    "FAISS metadata file must contain a list."
                )

            self.metadata = loaded_metadata

            # ----------------------------------------------------
            # Safety check.
            # ----------------------------------------------------

            if self.index.ntotal != len(
                self.metadata
            ):
                raise ValueError(
                    "FAISS index vector count does not match "
                    "metadata count."
                )

            return True

        except Exception as exc:

            print(
                f"Failed to load FAISS index: {exc}"
            )

            self.initialize()

            return False

    # ============================================================
    # REBUILD
    # ============================================================

    def rebuild(
        self,
        documents: list[dict[str, Any]],
    ) -> None:
        """
        Completely rebuild the FAISS index.
        """

        self.initialize()

        self.add_documents(
            documents
        )

        self.save()

    # ============================================================
    # REMOVE ALL
    # ============================================================

    def clear(self) -> None:
        """
        Clear the current in-memory index and metadata.
        """

        self.initialize()

    # ============================================================
    # INFORMATION
    # ============================================================

    def count(self) -> int:
        """
        Return the number of vectors stored.
        """

        self._ensure_initialized()

        return int(
            self.index.ntotal
        )

    def is_empty(self) -> bool:
        """
        Check whether the FAISS index contains vectors.
        """

        return self.count() == 0

    def get_dimension(self) -> int:
        """
        Return the embedding dimension.
        """

        return self.embedding_service.get_dimension()