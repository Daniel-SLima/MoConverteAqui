from pathlib import Path

import pytest
from PIL import Image

from moconverte.models import JobOptions, Operation
from moconverte.services.images import images_to_pdf, inspect_image, process_image


@pytest.fixture
def rotated_jpeg(tmp_path: Path) -> Path:
    source = tmp_path / "rotated.jpg"
    image = Image.new("RGB", (80, 40), color="red")
    exif = Image.Exif()
    exif[274] = 6
    image.save(source, exif=exif)
    return source


@pytest.fixture
def jpeg_file(tmp_path: Path) -> Path:
    source = tmp_path / "photo.jpg"
    Image.new("RGB", (1600, 900), color="blue").save(source)
    return source


@pytest.fixture
def red_png(tmp_path: Path) -> Path:
    source = tmp_path / "red.png"
    Image.new("RGB", (80, 40), color="red").save(source)
    return source


@pytest.fixture
def blue_png(tmp_path: Path) -> Path:
    source = tmp_path / "blue.png"
    Image.new("RGB", (40, 80), color="blue").save(source)
    return source


def test_inspect_image_reports_file_format_and_dimensions(jpeg_file: Path):
    info = inspect_image(jpeg_file)

    assert info.path == jpeg_file
    assert info.format == "JPEG"
    assert info.width == 1600
    assert info.height == 900


def test_process_image_applies_exif_orientation_and_keeps_original(
    tmp_path: Path, rotated_jpeg: Path
):
    result = process_image(
        rotated_jpeg,
        tmp_path / "fixed.jpg",
        JobOptions(Operation.COMPRESS_IMAGE),
    )

    assert result.success is True
    assert Image.open(result.output_path).size == (40, 80)
    assert rotated_jpeg.exists()
    assert Image.open(rotated_jpeg).size == (80, 40)


def test_low_manual_quality_returns_nonblocking_warning(tmp_path: Path, jpeg_file: Path):
    result = process_image(
        jpeg_file,
        tmp_path / "small.jpg",
        JobOptions(Operation.COMPRESS_IMAGE, manual_quality=25),
    )

    assert result.success is True
    assert result.output_path.exists()
    assert "legibilidade" in result.warnings[0].lower()


@pytest.mark.parametrize(
    ("width", "height", "expected_size"),
    [
        (800, None, (800, 450)),
        (None, 450, (800, 450)),
        (800, 300, (533, 300)),
    ],
)
def test_process_image_resizes_to_optional_constraints_preserving_aspect_ratio(
    tmp_path: Path,
    jpeg_file: Path,
    width: int | None,
    height: int | None,
    expected_size: tuple[int, int],
):
    result = process_image(
        jpeg_file,
        tmp_path / "resized.jpg",
        JobOptions(Operation.COMPRESS_IMAGE, width=width, height=height),
    )

    assert result.success is True
    assert Image.open(result.output_path).size == expected_size


def test_low_max_dimension_returns_nonblocking_warning(tmp_path: Path, jpeg_file: Path):
    result = process_image(
        jpeg_file,
        tmp_path / "compact.jpg",
        JobOptions(Operation.COMPRESS_IMAGE, max_dimension=1000),
    )

    assert result.success is True
    assert Image.open(result.output_path).size == (1000, 562)
    assert "legibilidade" in result.warnings[0].lower()


def test_images_to_pdf_keeps_user_order(tmp_path: Path, red_png: Path, blue_png: Path):
    target = tmp_path / "photos.pdf"

    result = images_to_pdf(
        [red_png, blue_png], target, JobOptions(Operation.IMAGES_TO_PDF)
    )

    from pypdf import PdfReader

    assert result.success is True
    pages = PdfReader(target).pages
    assert len(pages) == 2
    assert pages[0].mediabox.width > pages[0].mediabox.height
    assert pages[1].mediabox.width < pages[1].mediabox.height
    assert red_png.exists()
    assert blue_png.exists()
