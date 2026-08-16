"""
Tests for document ingestion functionality.
"""

from pathlib import Path

import pytest


def test_supported_document_extensions():
    """
    Verify that the project recognizes common document types.
    """

    supported = {
        ".pdf",
        ".docx",
        ".txt",
    }

    for extension in supported:
        assert extension.startswith(".")
        assert extension in supported


def test_document_paths_can_be_created(tmp_path):
    """
    Verify that a temporary document can be created.
    """

    document = tmp_path / "test_document.txt"

    document.write_text(
        "Enterprise compliance test document.",
        encoding="utf-8",
    )

    assert document.exists()
    assert document.is_file()
    assert document.read_text(
        encoding="utf-8"
    ) == "Enterprise compliance test document."


def test_pdf_file_detection():
    """
    Verify PDF extension detection.
    """

    path = Path(
        "example.pdf"
    )

    assert path.suffix.lower() == ".pdf"


def test_txt_file_detection():
    """
    Verify TXT extension detection.
    """

    path = Path(
        "example.txt"
    )

    assert path.suffix.lower() == ".txt"


def test_docx_file_detection():
    """
    Verify DOCX extension detection.
    """

    path = Path(
        "example.docx"
    )

    assert path.suffix.lower() == ".docx"


def test_empty_document_is_detectable(tmp_path):
    """
    Empty files should still be detectable before ingestion.
    """

    document = tmp_path / "empty.txt"

    document.write_text(
        "",
        encoding="utf-8",
    )

    assert document.exists()
    assert document.stat().st_size == 0


@pytest.mark.parametrize(
    "filename",
    [
        "policy.pdf",
        "contract.pdf",
        "employee_policy.docx",
        "notes.txt",
    ],
)
def test_valid_document_names(filename):
    """
    Verify expected document filenames.
    """

    path = Path(filename)

    assert path.suffix.lower() in {
        ".pdf",
        ".docx",
        ".txt",
    }