from pathlib import Path
from typing import Any

import fitz  # PyMuPDF


class PDFLoader:
    """
    Loads text and metadata from PDF documents.

    Each PDF page is returned separately so that page-level
    source references can be preserved for RAG citations.
    """

    SUPPORTED_EXTENSIONS = {".pdf"}

    def load(self, file_path: str | Path) -> list[dict[str, Any]]:
        """
        Load a PDF and return page-level documents.

        Returns:

        [
            {
                "content": "...",
                "page_number": 1,
                "source": "example.pdf",
                "source_path": "...",
                "metadata": {...}
            }
        ]
        """

        path = Path(file_path)

        self._validate_file(path)

        pages: list[dict[str, Any]] = []

        try:
            with fitz.open(str(path)) as pdf:
                total_pages = len(pdf)

                for page_index, page in enumerate(pdf):
                    text = page.get_text("text").strip()

                    # Ignore completely empty pages.
                    if not text:
                        continue

                    pages.append(
                        {
                            "content": text,
                            "page_number": page_index + 1,
                            "source": path.name,
                            "source_path": str(path),
                            "metadata": {
                                "file_type": "pdf",
                                "page_number": page_index + 1,
                                "total_pages": total_pages,
                                "filename": path.name,
                            },
                        }
                    )

        except Exception as exc:
            raise RuntimeError(
                f"Failed to load PDF '{path}': {exc}"
            ) from exc

        return pages

    def load_text(self, file_path: str | Path) -> str:
        """
        Load the complete text from a PDF.
        """

        pages = self.load(file_path)

        return "\n\n".join(
            page["content"]
            for page in pages
        )

    def get_page_count(self, file_path: str | Path) -> int:
        """
        Return the total number of pages in a PDF.
        """

        path = Path(file_path)

        self._validate_file(path)

        try:
            with fitz.open(str(path)) as pdf:
                return len(pdf)

        except Exception as exc:
            raise RuntimeError(
                f"Failed to read PDF '{path}': {exc}"
            ) from exc

    @staticmethod
    def _validate_file(path: Path) -> None:
        """
        Validate that the supplied file exists and is a PDF.
        """

        if not path.exists():
            raise FileNotFoundError(
                f"PDF file not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Path is not a file: {path}"
            )

        if path.suffix.lower() not in PDFLoader.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported PDF file extension: {path.suffix}"
            )


def load_pdf(file_path: str | Path) -> list[dict[str, Any]]:
    """
    Convenience function for loading a PDF.
    """

    loader = PDFLoader()

    return loader.load(file_path)