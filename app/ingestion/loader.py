from pathlib import Path
from typing import Any

from app.ingestion.docx_loader import DOCXLoader
from app.ingestion.pdf_loader import PDFLoader


class DocumentLoader:
    """
    Unified document loader.

    Automatically selects the correct loader based on
    the file extension.

    Supported formats:
        - PDF
        - DOCX
    """

    SUPPORTED_EXTENSIONS = {
        ".pdf",
        ".docx",
    }

    def __init__(self) -> None:
        self.pdf_loader = PDFLoader()
        self.docx_loader = DOCXLoader()

    def load(
        self,
        file_path: str | Path,
    ) -> list[dict[str, Any]]:
        """
        Load a PDF or DOCX document.

        Returns a list of structured sections/pages.
        """

        path = Path(file_path)

        self._validate_file(path)

        extension = path.suffix.lower()

        if extension == ".pdf":
            return self.pdf_loader.load(path)

        if extension == ".docx":
            return self.docx_loader.load(path)

        raise ValueError(
            f"Unsupported document type: {extension}"
        )

    def load_text(
        self,
        file_path: str | Path,
    ) -> str:
        """
        Load a document and return all extracted text
        as a single string.
        """

        sections = self.load(file_path)

        return "\n\n".join(
            section["content"]
            for section in sections
            if section.get("content")
        )

    def get_document_type(
        self,
        file_path: str | Path,
    ) -> str:
        """
        Return the normalized document type.
        """

        path = Path(file_path)

        self._validate_file(path)

        extension = path.suffix.lower()

        if extension == ".pdf":
            return "pdf"

        if extension == ".docx":
            return "docx"

        raise ValueError(
            f"Unsupported document type: {extension}"
        )

    def is_supported(
        self,
        file_path: str | Path,
    ) -> bool:
        """
        Check whether a file type is supported.
        """

        path = Path(file_path)

        return (
            path.suffix.lower()
            in self.SUPPORTED_EXTENSIONS
        )

    def _validate_file(
        self,
        path: Path,
    ) -> None:
        """
        Validate the supplied document.
        """

        if not path.exists():
            raise FileNotFoundError(
                f"Document not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Path is not a file: {path}"
            )

        if not self.is_supported(path):
            raise ValueError(
                f"Unsupported document format: "
                f"{path.suffix}"
            )


# ============================================================
# SHARED LOADER
# ============================================================

_document_loader: DocumentLoader | None = None


def get_document_loader() -> DocumentLoader:
    """
    Return a shared DocumentLoader instance.
    """

    global _document_loader

    if _document_loader is None:
        _document_loader = DocumentLoader()

    return _document_loader


def load_document(
    file_path: str | Path,
) -> list[dict[str, Any]]:
    """
    Convenience function for loading a document.
    """

    return get_document_loader().load(
        file_path
    )