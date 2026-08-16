"""
Rebuild the FAISS vector index.

Usage:

    python scripts/rebuild_index.py

The script loads the application's configured index manager
and rebuilds the vector index from stored document chunks.
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.config import settings
from app.db.session import SessionLocal


# ================================================================
# INDEX PATH
# ================================================================

DEFAULT_INDEX_PATH = (
    "data/indexes/documents.faiss"
)


# ================================================================
# MAIN
# ================================================================

def main() -> None:

    print()
    print("=" * 60)
    print(" Enterprise Compliance Agent")
    print(" FAISS Index Rebuild")
    print("=" * 60)
    print()

    index_path = getattr(
        settings,
        "FAISS_INDEX_PATH",
        DEFAULT_INDEX_PATH,
    )

    print(
        f"Index path: {index_path}"
    )

    db = SessionLocal()

    try:

        # --------------------------------------------------------
        # Import here so application startup/import errors are
        # easier to understand.
        # --------------------------------------------------------

        from app.ingestion.index_manager import (
            IndexManager,
        )

        manager = IndexManager(
            db=db,
            index_path=index_path,
        )

        # --------------------------------------------------------
        # Rebuild index
        # --------------------------------------------------------

        manager.rebuild()

        print()
        print("=" * 60)
        print("FAISS index rebuilt successfully.")
        print("=" * 60)
        print()

    except AttributeError as exc:

        print()
        print(
            "IndexManager does not expose the expected "
            "'rebuild()' method."
        )

        print(
            f"Error: {exc}"
        )

        print()
        print(
            "Check app/ingestion/index_manager.py."
        )

        raise

    finally:

        db.close()


# ================================================================
# ENTRY POINT
# ================================================================

if __name__ == "__main__":

    main()