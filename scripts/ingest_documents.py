"""
Ingest documents from a directory.

Usage:

    python scripts/ingest_documents.py data/documents

or:

    python scripts/ingest_documents.py data/documents/sample.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.db.session import SessionLocal
from app.services.document_service import DocumentService


# ================================================================
# SUPPORTED FILES
# ================================================================

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
}


# ================================================================
# FIND FILES
# ================================================================

def collect_files(
    path: Path,
) -> list[Path]:

    if path.is_file():

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:

            raise ValueError(
                f"Unsupported file type: {path.suffix}"
            )

        return [path]

    if not path.exists():

        raise FileNotFoundError(
            f"Path does not exist: {path}"
        )

    files = [
        file
        for file in path.rglob("*")
        if file.is_file()
        and file.suffix.lower()
        in SUPPORTED_EXTENSIONS
    ]

    return sorted(files)


# ================================================================
# INGEST
# ================================================================

def ingest_file(
    service: DocumentService,
    file_path: Path,
) -> None:

    print()
    print(
        f"Processing: {file_path}"
    )

    # ------------------------------------------------------------
    # The DocumentService should own the actual ingestion logic.
    # ------------------------------------------------------------

    try:

        # Try the common service method.
        result = service.ingest_document(
            file_path=file_path,
        )

        print(
            f"Successfully processed: {file_path.name}"
        )

        if result is not None:

            print(
                f"Result: {result}"
            )

    except AttributeError:

        # Some project versions may expose a different
        # service method name.
        raise RuntimeError(
            "DocumentService does not expose "
            "'ingest_document(file_path=...)'. "
            "Open app/services/document_service.py "
            "and use its existing ingestion method."
        )


# ================================================================
# MAIN
# ================================================================

def main() -> None:

    if len(sys.argv) < 2:

        print(
            "Usage:"
        )

        print(
            "  python scripts/ingest_documents.py "
            "PATH"
        )

        sys.exit(1)

    input_path = Path(
        sys.argv[1]
    ).resolve()

    files = collect_files(
        input_path
    )

    if not files:

        print(
            "No supported documents found."
        )

        return

    print()
    print("=" * 60)
    print(" Enterprise Compliance Agent")
    print(" Document Ingestion")
    print("=" * 60)
    print()

    print(
        f"Found {len(files)} document(s)."
    )

    db = SessionLocal()

    try:

        service = DocumentService(
            db=db
        )

        successful = 0
        failed = 0

        for file_path in files:

            try:

                ingest_file(
                    service,
                    file_path,
                )

                successful += 1

            except Exception as exc:

                failed += 1

                print()
                print(
                    f"FAILED: {file_path.name}"
                )

                print(
                    f"ERROR: {exc}"
                )

        print()
        print("=" * 60)
        print("Ingestion completed.")
        print("=" * 60)
        print(
            f"Successful : {successful}"
        )
        print(
            f"Failed     : {failed}"
        )
        print()

    finally:

        db.close()


# ================================================================
# ENTRY POINT
# ================================================================

if __name__ == "__main__":

    main()