import re
from typing import Any


class DocumentChunker:
    """
    Splits extracted document text into smaller chunks
    suitable for embedding and vector retrieval.

    The chunker uses word-based chunking with overlap.

    Example:

        chunk_size = 500
        chunk_overlap = 100

    This means every chunk contains approximately 500 words,
    and the next chunk reuses the last 100 words from the
    previous chunk.
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
        min_chunk_size: int = 50,
    ) -> None:

        if chunk_size <= 0:
            raise ValueError(
                "chunk_size must be greater than 0."
            )

        if chunk_overlap < 0:
            raise ValueError(
                "chunk_overlap cannot be negative."
            )

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than "
                "chunk_size."
            )

        if min_chunk_size <= 0:
            raise ValueError(
                "min_chunk_size must be greater than 0."
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    # ============================================================
    # MAIN CHUNKING METHOD
    # ============================================================

    def chunk_text(
        self,
        text: str,
    ) -> list[str]:
        """
        Split plain text into overlapping chunks.
        """

        cleaned_text = self.clean_text(text)

        if not cleaned_text:
            return []

        words = cleaned_text.split()

        if not words:
            return []

        chunks: list[str] = []

        start = 0

        while start < len(words):

            end = min(
                start + self.chunk_size,
                len(words),
            )

            chunk_words = words[start:end]

            chunk = " ".join(
                chunk_words
            ).strip()

            if chunk:
                chunks.append(chunk)

            if end >= len(words):
                break

            next_start = (
                end - self.chunk_overlap
            )

            # Prevent an infinite loop.
            if next_start <= start:
                next_start = end

            start = next_start

        return chunks

    # ============================================================
    # STRUCTURED DOCUMENT CHUNKING
    # ============================================================

    def chunk_documents(
        self,
        documents: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Convert loader output into RAG-ready chunks.

        Input example:

        {
            "content": "...",
            "page_number": 12,
            "source": "contract.pdf",
            "source_path": "...",
            "metadata": {...}
        }

        Output example:

        {
            "chunk_id": "...",
            "chunk_index": 0,
            "content": "...",
            "source": "contract.pdf",
            "page": 12,
            "metadata": {...}
        }
        """

        if not documents:
            return []

        chunks: list[dict[str, Any]] = []

        global_chunk_index = 0

        for document_index, document in enumerate(
            documents
        ):

            content = document.get(
                "content",
                "",
            )

            if not content:
                continue

            document_chunks = self.chunk_text(
                content
            )

            for local_chunk_index, chunk in enumerate(
                document_chunks
            ):

                metadata = dict(
                    document.get(
                        "metadata",
                        {},
                    )
                    or {}
                )

                metadata.update(
                    {
                        "document_index": document_index,
                        "local_chunk_index": local_chunk_index,
                    }
                )

                source = document.get(
                    "source",
                    "unknown",
                )

                page = document.get(
                    "page_number"
                )

                if page is not None:
                    source_reference = (
                        f"{source}#page={page}"
                    )
                else:
                    source_reference = source

                chunk_record = {
                    "chunk_id": (
                        f"chunk_{global_chunk_index}"
                    ),
                    "chunk_index": global_chunk_index,
                    "content": chunk,
                    "source": source,
                    "page": page,
                    "source_reference": source_reference,
                    "source_path": document.get(
                        "source_path"
                    ),
                    "section_type": document.get(
                        "section_type"
                    ),
                    "metadata": metadata,
                }

                chunks.append(
                    chunk_record
                )

                global_chunk_index += 1

        return chunks

    # ============================================================
    # TEXT CLEANING
    # ============================================================

    @staticmethod
    def clean_text(
        text: str,
    ) -> str:
        """
        Normalize extracted document text.

        Removes:
        - Excess whitespace
        - Repeated newlines
        - Leading/trailing whitespace
        """

        if not text:
            return ""

        text = text.replace(
            "\x00",
            " ",
        )

        text = text.replace(
            "\r\n",
            "\n",
        )

        text = text.replace(
            "\r",
            "\n",
        )

        # Normalize spaces/tabs.
        text = re.sub(
            r"[ \t]+",
            " ",
            text,
        )

        # Normalize excessive newlines.
        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text,
        )

        # Remove whitespace around newlines.
        text = re.sub(
            r" *\n *",
            "\n",
            text,
        )

        return text.strip()

    # ============================================================
    # SENTENCE-AWARE CHUNKING
    # ============================================================

    def chunk_by_sentences(
        self,
        text: str,
    ) -> list[str]:
        """
        Create chunks while attempting to preserve sentence
        boundaries.

        This method is useful for documents where sentence
        integrity is important.
        """

        cleaned_text = self.clean_text(text)

        if not cleaned_text:
            return []

        sentences = re.split(
            r"(?<=[.!?])\s+",
            cleaned_text,
        )

        chunks: list[str] = []

        current_words: list[str] = []

        for sentence in sentences:

            sentence_words = sentence.split()

            if not sentence_words:
                continue

            if (
                len(current_words)
                + len(sentence_words)
                <= self.chunk_size
            ):
                current_words.extend(
                    sentence_words
                )

            else:
                if current_words:
                    chunks.append(
                        " ".join(
                            current_words
                        ).strip()
                    )

                overlap_words = (
                    current_words[
                        -self.chunk_overlap :
                    ]
                    if self.chunk_overlap > 0
                    else []
                )

                current_words = (
                    overlap_words
                    + sentence_words
                )

        if current_words:
            final_chunk = " ".join(
                current_words
            ).strip()

            if final_chunk:
                chunks.append(
                    final_chunk
                )

        return chunks

    # ============================================================
    # CHUNK STATISTICS
    # ============================================================

    def get_statistics(
        self,
        chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Return useful statistics about generated chunks.
        """

        if not chunks:
            return {
                "total_chunks": 0,
                "average_words": 0,
                "min_words": 0,
                "max_words": 0,
                "total_words": 0,
            }

        word_counts = [
            len(
                chunk.get(
                    "content",
                    "",
                ).split()
            )
            for chunk in chunks
        ]

        total_words = sum(
            word_counts
        )

        return {
            "total_chunks": len(chunks),
            "average_words": round(
                total_words / len(word_counts),
                2,
            ),
            "min_words": min(
                word_counts
            ),
            "max_words": max(
                word_counts
            ),
            "total_words": total_words,
        }


# ================================================================
# DEFAULT CHUNKER
# ================================================================

_chunker: DocumentChunker | None = None


def get_chunker() -> DocumentChunker:
    """
    Return a shared DocumentChunker instance.
    """

    global _chunker

    if _chunker is None:
        _chunker = DocumentChunker(
            chunk_size=500,
            chunk_overlap=100,
            min_chunk_size=50,
        )

    return _chunker


def chunk_document(
    documents: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Convenience function for chunking structured documents.
    """

    return get_chunker().chunk_documents(
        documents
    )


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 100,
) -> list[str]:
    """
    Convenience function for splitting plain text
    into overlapping chunks.
    """

    chunker = DocumentChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        min_chunk_size=50,
    )

    return chunker.chunk_text(text)