from typing import Any

from app.config import settings
from app.ingestion.index_manager import get_index_manager


class Retriever:
    """
    High-level RAG retrieval service.

    This class sits between the LangGraph retrieval agent
    and the FAISS vector store.

    Responsibilities:
    - Receive a user query
    - Search FAISS
    - Apply similarity threshold
    - Return relevant chunks
    - Calculate retrieval confidence
    - Provide a clean result format to LangGraph
    """

    def __init__(
        self,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
    ):
        self.top_k = (
            top_k
            if top_k is not None
            else settings.TOP_K
        )

        self.similarity_threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.SIMILARITY_THRESHOLD
        )

        self.index_manager = get_index_manager()

    # ============================================================
    # RETRIEVE
    # ============================================================

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve the most relevant document chunks.

        Args:
            query:
                User's natural-language question.

            top_k:
                Number of chunks to retrieve.

        Returns:
            List of relevant chunks.
        """

        if not query or not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        query = query.strip()

        k = (
            top_k
            if top_k is not None
            else self.top_k
        )

        results = self.index_manager.search(
            query=query,
            top_k=k,
            similarity_threshold=self.similarity_threshold,
        )

        return results

    # ============================================================
    # RETRIEVE WITH CONFIDENCE
    # ============================================================

    def retrieve_with_confidence(
        self,
        query: str,
        top_k: int | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve chunks and calculate an overall retrieval
        confidence score.

        The confidence is based on the strongest similarity
        score returned by FAISS.
        """

        results = self.retrieve(
            query=query,
            top_k=top_k,
        )

        if not results:
            return {
                "query": query,
                "documents": [],
                "confidence": 0.0,
                "has_results": False,
                "low_confidence": True,
            }

        scores = [
            float(result["score"])
            for result in results
        ]

        max_score = max(scores)

        average_score = (
            sum(scores) / len(scores)
        )

        # Weighted confidence:
        # strongest result is more important than
        # the average of weaker results.
        confidence = (
            (max_score * 0.7)
            + (average_score * 0.3)
        )

        confidence = max(
            0.0,
            min(
                1.0,
                confidence,
            ),
        )

        low_confidence = (
            confidence < settings.CONFIDENCE_THRESHOLD
        )

        return {
            "query": query,
            "documents": results,
            "confidence": round(
                confidence,
                4,
            ),
            "has_results": True,
            "low_confidence": low_confidence,
            "max_similarity": round(
                max_score,
                4,
            ),
            "average_similarity": round(
                average_score,
                4,
            ),
        }

    # ============================================================
    # RETRIEVE CONTEXT
    # ============================================================

    def retrieve_context(
        self,
        query: str,
        top_k: int | None = None,
    ) -> dict[str, Any]:
        """
        Retrieve chunks and create a formatted context string
        for the LLM.

        This will eventually be consumed by the
        generation agent.
        """

        retrieval = self.retrieve_with_confidence(
            query=query,
            top_k=top_k,
        )

        documents = retrieval["documents"]

        context_parts: list[str] = []

        for index, document in enumerate(
            documents,
            start=1,
        ):
            source = document.get(
                "source",
                "Unknown source",
            )

            page = document.get(
                "page"
            )

            score = document.get(
                "score",
                0.0,
            )

            content = document.get(
                "content",
                "",
            )

            if page is not None:
                source_label = (
                    f"{source}, page {page}"
                )
            else:
                source_label = source

            context_parts.append(
                (
                    f"[SOURCE {index}]\n"
                    f"Document: {source_label}\n"
                    f"Similarity: {score:.4f}\n"
                    f"Content:\n{content}"
                )
            )

        context = "\n\n".join(
            context_parts
        )

        return {
            **retrieval,
            "context": context,
        }

    # ============================================================
    # SOURCE EXTRACTION
    # ============================================================

    def get_sources(
        self,
        results: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Extract clean source information for the API,
        audit logs, and frontend.
        """

        sources: list[dict[str, Any]] = []

        seen: set[str] = set()

        for result in results:
            source = result.get(
                "source",
                "Unknown source",
            )

            page = result.get(
                "page"
            )

            source_key = (
                f"{source}:{page}"
            )

            if source_key in seen:
                continue

            seen.add(source_key)

            sources.append(
                {
                    "source": source,
                    "page": page,
                    "score": round(
                        float(
                            result.get(
                                "score",
                                0.0,
                            )
                        ),
                        4,
                    ),
                    "document_id": result.get(
                        "document_id"
                    ),
                    "chunk_id": result.get(
                        "chunk_id"
                    ),
                }
            )

        return sources

    # ============================================================
    # RETRIEVAL STATUS
    # ============================================================

    def get_retrieval_status(
        self,
        query: str,
    ) -> dict[str, Any]:
        """
        Return a simple retrieval status.

        Useful for the verifier agent.
        """

        result = self.retrieve_with_confidence(
            query=query
        )

        if not result["has_results"]:
            status = "NO_RESULTS"

        elif result["low_confidence"]:
            status = "LOW_CONFIDENCE"

        else:
            status = "GOOD"

        return {
            **result,
            "status": status,
        }


# ================================================================
# SHARED RETRIEVER
# ================================================================

_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    """
    Return a shared Retriever instance.
    """

    global _retriever

    if _retriever is None:
        _retriever = Retriever()

    return _retriever