from pathlib import Path
from typing import Any

from docx import Document as DocxDocument


class DOCXLoader:
    """
    Loads text and metadata from Microsoft Word DOCX documents.

    Paragraphs are preserved in their original order.
    Tables are also extracted because enterprise documents
    frequently store important information inside tables.
    """

    SUPPORTED_EXTENSIONS = {
        ".docx",
    }

    def load(self, file_path: str | Path) -> list[dict[str, Any]]:
        """
        Load a DOCX document.

        Returns a list of structured document sections.
        """

        path = Path(file_path)

        self._validate_file(path)

        sections: list[dict[str, Any]] = []

        try:
            document = DocxDocument(str(path))

            # ----------------------------------------------------
            # PARAGRAPHS
            # ----------------------------------------------------

            paragraph_index = 0

            for paragraph in document.paragraphs:
                text = paragraph.text.strip()

                if not text:
                    continue

                sections.append(
                    {
                        "content": text,
                        "section_type": "paragraph",
                        "section_index": paragraph_index,
                        "source": path.name,
                        "source_path": str(path),
                        "metadata": {
                            "file_type": "docx",
                            "section_type": "paragraph",
                            "section_index": paragraph_index,
                            "filename": path.name,
                        },
                    }
                )

                paragraph_index += 1

            # ----------------------------------------------------
            # TABLES
            # ----------------------------------------------------

            for table_index, table in enumerate(
                document.tables
            ):
                table_text = self._extract_table(
                    table
                )

                if not table_text:
                    continue

                sections.append(
                    {
                        "content": table_text,
                        "section_type": "table",
                        "section_index": table_index,
                        "source": path.name,
                        "source_path": str(path),
                        "metadata": {
                            "file_type": "docx",
                            "section_type": "table",
                            "table_index": table_index,
                            "filename": path.name,
                        },
                    }
                )

        except Exception as exc:
            raise RuntimeError(
                f"Failed to load DOCX '{path}': {exc}"
            ) from exc

        return sections

    def load_text(self, file_path: str | Path) -> str:
        """
        Load all available DOCX text into one string.
        """

        sections = self.load(file_path)

        return "\n\n".join(
            section["content"]
            for section in sections
        )

    @staticmethod
    def _extract_table(table: Any) -> str:
        """
        Convert a DOCX table into readable text.

        Example:

        | Employee | Department | Salary |
        | John     | IT         | 50000  |

        becomes:

        Employee: John | Department: IT | Salary: 50000
        """

        rows: list[str] = []

        for row in table.rows:
            cells = []

            for cell in row.cells:
                cell_text = " ".join(
                    line.strip()
                    for line in cell.text.splitlines()
                    if line.strip()
                )

                cells.append(cell_text)

            if any(cells):
                rows.append(
                    " | ".join(cells)
                )

        return "\n".join(rows)

    @staticmethod
    def _validate_file(path: Path) -> None:
        """
        Validate that the supplied file exists and is DOCX.
        """

        if not path.exists():
            raise FileNotFoundError(
                f"DOCX file not found: {path}"
            )

        if not path.is_file():
            raise ValueError(
                f"Path is not a file: {path}"
            )

        if (
            path.suffix.lower()
            not in DOCXLoader.SUPPORTED_EXTENSIONS
        ):
            raise ValueError(
                f"Unsupported DOCX file extension: {path.suffix}"
            )


def load_docx(
    file_path: str | Path,
) -> list[dict[str, Any]]:
    """
    Convenience function for loading a DOCX file.
    """

    loader = DOCXLoader()

    return loader.load(file_path)