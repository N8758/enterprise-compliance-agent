"""
Embedding service for document chunks and queries.

Uses Sentence Transformers locally to generate normalized
vector embeddings for the RAG / FAISS pipeline.
"""

from functools import lru_cache
from typing import Sequence

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingService:
    """
    Creates vector embeddings for document chunks and queries.

    Default model:
        all-MiniLM-L6-v2

    The model runs locally and does not require an API key.
    """

    def __init__(
        self,
        model_name: str | None = None,
    ):
        # --------------------------------------------------------
        # Model configuration
        # --------------------------------------------------------

        self.model_name = (
            model_name
            or settings.EMBEDDING_MODEL
            or "sentence-transformers/all-MiniLM-L6-v2"
        )

        # --------------------------------------------------------
        # Explicitly use CPU.
        #
        # This application is currently running locally and the
        # traceback shows a PyTorch meta-tensor/device-loading
        # problem. Explicit CPU loading avoids automatic device
        # selection.
        # --------------------------------------------------------

        self.device = "cpu"

        # --------------------------------------------------------
        # Load SentenceTransformer.
        #
        # low_cpu_mem_usage=False is intentional.
        #
        # It prevents Hugging Face from using the low-memory/meta
        # loading path, which is the source of the error:
        #
        # Cannot copy out of meta tensor; no data!
        # --------------------------------------------------------

        try:

            self.model = SentenceTransformer(
                self.model_name,
                device=self.device,
                model_kwargs={
                    "torch_dtype": torch.float32,
                    "low_cpu_mem_usage": False,
                },
            )

        except TypeError:
            # ----------------------------------------------------
            # Compatibility fallback.
            #
            # Some installed Sentence Transformers / Transformers
            # combinations may not accept all model_kwargs.
            # In that case, load explicitly on CPU without them.
            # ----------------------------------------------------

            self.model = SentenceTransformer(
                self.model_name,
                device=self.device,
            )

        # --------------------------------------------------------
        # Make absolutely sure the model is on CPU.
        # --------------------------------------------------------

        self.model.to(self.device)

        # --------------------------------------------------------
        # Store embedding dimension.
        # --------------------------------------------------------

        self.dimension = (
            self.model.get_sentence_embedding_dimension()
        )

        if not self.dimension:
            raise RuntimeError(
                "Unable to determine embedding dimension."
            )

    # ============================================================
    # SINGLE TEXT
    # ============================================================

    def embed_text(
        self,
        text: str,
    ) -> np.ndarray:
        """
        Convert a single text string into a normalized embedding.

        Returns:
            float32 numpy array.
        """

        if not isinstance(text, str):
            raise TypeError(
                "Text must be a string."
            )

        text = text.strip()

        if not text:
            raise ValueError(
                "Cannot create an embedding for empty text."
            )

        embedding = self.model.encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
            device=self.device,
        )

        return np.asarray(
            embedding,
            dtype=np.float32,
        )

    # ============================================================
    # MULTIPLE DOCUMENTS
    # ============================================================

    def embed_documents(
        self,
        texts: Sequence[str],
    ) -> np.ndarray:
        """
        Convert multiple document chunks into embeddings.

        Returns:
            numpy array with shape:

            (
                number_of_documents,
                embedding_dimension
            )
        """

        if not texts:
            raise ValueError(
                "Cannot create embeddings for an empty document list."
            )

        cleaned_texts = []

        for text in texts:

            if not isinstance(text, str):
                continue

            cleaned = text.strip()

            if cleaned:
                cleaned_texts.append(cleaned)

        if not cleaned_texts:
            raise ValueError(
                "All provided documents are empty."
            )

        embeddings = self.model.encode(
            cleaned_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
            device=self.device,
        )

        return np.asarray(
            embeddings,
            dtype=np.float32,
        )

    # ============================================================
    # QUERY
    # ============================================================

    def embed_query(
        self,
        query: str,
    ) -> np.ndarray:
        """
        Create an embedding for a user query.
        """

        return self.embed_text(
            query
        )

    # ============================================================
    # DIMENSION
    # ============================================================

    def get_dimension(self) -> int:
        """
        Return the embedding vector dimension.
        """

        return self.dimension


# ================================================================
# CACHED SINGLETON
# ================================================================

@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    """
    Return a cached embedding service.

    The Sentence Transformer model is expensive to load,
    therefore only one instance is created and reused.
    """

    return EmbeddingService()