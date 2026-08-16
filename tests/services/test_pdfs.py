from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from moconverte.models import JobOptions, Operation, QualityProfile
from moconverte.services import pdfs
from moconverte.services.pdfs import (
    PasswordProtectedPdfError,
    compress_pdf,
    extract_pages,
    merge_pdfs,
    pdf_to_images,
    rotate_pages,
    split_pdf,
)


def _make_pdf(path: Path, widths: list[int]) -> Path:
    writer = PdfWriter()
    for width in widths:
        writer.add_blank_page(width=width, height=100)
    with path.open("wb") as stream:
        writer.write(stream)
    return path


@pytest.fixture
def two_page_pdf(tmp_path: Path) -> Path:
    return _make_pdf(tmp_path / "two-page.pdf", [200, 300])


@pytest.fixture
def one_page_pdf(tmp_path: Path) -> Path:
    return _make_pdf(tmp_path / "one-page.pdf", [400])


@pytest.fixture
def encrypted_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "protected.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=100)
    writer.encrypt("secret")
    with path.open("wb") as stream:
        writer.write(stream)
    return path


def test_merge_preserves_input_order_and_page_count(
    tmp_path: Path, two_page_pdf: Path, one_page_pdf: Path
):
    target = tmp_path / "merged.pdf"

    result = merge_pdfs([two_page_pdf, one_page_pdf], target)

    reader = PdfReader(target)
    assert result.success is True
    assert [page.mediabox.width for page in reader.pages] == [200, 300, 400]


def test_encrypted_pdf_is_reported_without_output(tmp_path: Path, encrypted_pdf: Path):
    target = tmp_path / "out.pdf"

    with pytest.raises(PasswordProtectedPdfError):
        merge_pdfs([encrypted_pdf], target)

    assert not target.exists()


def test_split_writes_one_pdf_per_requested_range(tmp_path: Path, two_page_pdf: Path):
    results = split_pdf(two_page_pdf, tmp_path / "parts", [range(1, 2), range(2, 3)])

    assert [result.success for result in results] == [True, True]
    assert [len(PdfReader(result.output_path).pages) for result in results] == [1, 1]
    assert [PdfReader(result.output_path).pages[0].mediabox.width for result in results] == [200, 300]


def test_extract_pages_keeps_selected_page_order(tmp_path: Path, two_page_pdf: Path):
    target = tmp_path / "extracted.pdf"

    result = extract_pages(two_page_pdf, target, [1, 2])

    assert result.success is True
    assert [page.mediabox.width for page in PdfReader(target).pages] == [200, 300]


def test_rotate_pages_rotates_only_requested_pages(tmp_path: Path, two_page_pdf: Path):
    target = tmp_path / "rotated.pdf"

    result = rotate_pages(two_page_pdf, target, [2], 90)

    reader = PdfReader(target)
    assert result.success is True
    assert reader.pages[0].get("/Rotate", 0) == 0
    assert reader.pages[1].get("/Rotate", 0) == 90


@pytest.mark.parametrize("pages", [[0], [3], [2, 1]])
def test_extract_pages_rejects_non_one_based_unsorted_or_out_of_range_selection(
    tmp_path: Path, two_page_pdf: Path, pages: list[int]
):
    target = tmp_path / "invalid.pdf"

    with pytest.raises(ValueError):
        extract_pages(two_page_pdf, target, pages)

    assert not target.exists()


@pytest.mark.skipif(pdfs.fitz is None, reason="PyMuPDF não está instalado neste ambiente")
def test_pdf_to_images_writes_one_png_per_page(tmp_path: Path, two_page_pdf: Path):
    results = pdf_to_images(
        two_page_pdf, tmp_path, JobOptions(Operation.PDF_TO_IMAGES)
    )

    assert [item.output_path.name for item in results] == [
        "two-page_page_1.png",
        "two-page_page_2.png",
    ]
    assert [item.success for item in results] == [True, True]


@pytest.mark.skipif(pdfs.fitz is None, reason="PyMuPDF não está instalado neste ambiente")
def test_compress_pdf_rasterizes_pages_and_warns_that_text_is_not_selectable(
    tmp_path: Path, two_page_pdf: Path
):
    target = tmp_path / "compressed.pdf"

    result = compress_pdf(
        two_page_pdf,
        target,
        JobOptions(Operation.COMPRESS_PDF, profile=QualityProfile.SMALLER_FILE),
    )

    assert result.success is True
    assert len(PdfReader(target).pages) == 2
    assert any("texto" in warning.lower() and "imagem" in warning.lower() for warning in result.warnings)
    assert two_page_pdf.exists()


def test_pdf_rendering_requires_pymupdf_without_creating_output(
    tmp_path: Path, two_page_pdf: Path, monkeypatch: pytest.MonkeyPatch
):
    target = tmp_path / "compressed.pdf"
    monkeypatch.setattr(pdfs, "fitz", None)

    with pytest.raises(RuntimeError, match="PyMuPDF"):
        compress_pdf(two_page_pdf, target, JobOptions(Operation.COMPRESS_PDF))

    assert not target.exists()
