"""Offline PDF page operations that never alter their source files."""

from pathlib import Path

from pypdf import PdfReader, PdfWriter

from moorganiza.models import JobResult


class PasswordProtectedPdfError(ValueError):
    """Raised when an operation receives a PDF that requires a password."""


def merge_pdfs(sources: list[Path], target: Path) -> JobResult:
    """Merge PDFs in the supplied order into ``target``."""
    if not sources:
        raise ValueError("Selecione ao menos um PDF para mesclar.")

    normalized_sources = [Path(source) for source in sources]
    target = Path(target)
    _ensure_target_is_not_source(normalized_sources, target)

    writer = PdfWriter()
    for source in normalized_sources:
        with source.open("rb") as stream:
            reader = PdfReader(stream)
            _raise_if_password_protected(reader, source)
            for page in reader.pages:
                writer.add_page(page)

    _write_writer(writer, target)
    return JobResult.success_for(
        normalized_sources[0], target, sum(source.stat().st_size for source in normalized_sources), target.stat().st_size
    )


def split_pdf(source: Path, target_dir: Path, ranges: list[range]) -> list[JobResult]:
    """Create one PDF per one-based page range."""
    source = Path(source)
    target_dir = Path(target_dir)
    with source.open("rb") as stream:
        reader = PdfReader(stream)
        _raise_if_password_protected(reader, source)
        page_groups = [_validate_pages(list(page_range), len(reader.pages)) for page_range in ranges]
        if not page_groups:
            raise ValueError("Selecione ao menos um intervalo de páginas.")

        writers = []
        for pages in page_groups:
            writer = PdfWriter()
            for page_number in pages:
                writer.add_page(reader.pages[page_number - 1])
            writers.append(writer)

    results: list[JobResult] = []
    for index, writer in enumerate(writers, start=1):
        target = target_dir / f"{source.stem}_part_{index}.pdf"
        _ensure_target_is_not_source([source], target)
        _write_writer(writer, target)
        results.append(JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size))
    return results


def extract_pages(source: Path, target: Path, pages: list[int]) -> JobResult:
    """Write the selected one-based pages to a new PDF."""
    source = Path(source)
    target = Path(target)
    _ensure_target_is_not_source([source], target)
    with source.open("rb") as stream:
        reader = PdfReader(stream)
        _raise_if_password_protected(reader, source)
        selected_pages = _validate_pages(pages, len(reader.pages))
        writer = PdfWriter()
        for page_number in selected_pages:
            writer.add_page(reader.pages[page_number - 1])

    _write_writer(writer, target)
    return JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size)


def rotate_pages(source: Path, target: Path, pages: list[int], degrees: int) -> JobResult:
    """Rotate selected one-based pages by a multiple of 90 degrees."""
    if degrees % 90:
        raise ValueError("A rotação deve ser um múltiplo de 90 graus.")

    source = Path(source)
    target = Path(target)
    _ensure_target_is_not_source([source], target)
    with source.open("rb") as stream:
        reader = PdfReader(stream)
        _raise_if_password_protected(reader, source)
        selected_pages = _validate_pages(pages, len(reader.pages))
        selected_page_numbers = set(selected_pages)
        writer = PdfWriter()
        for page_number, page in enumerate(reader.pages, start=1):
            if page_number in selected_page_numbers:
                page.rotate(degrees)
            writer.add_page(page)

    _write_writer(writer, target)
    return JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size)


def _raise_if_password_protected(reader: PdfReader, source: Path) -> None:
    if reader.is_encrypted:
        raise PasswordProtectedPdfError(f"O PDF protegido por senha não pode ser processado: {source.name}")


def _validate_pages(pages: list[int], page_count: int) -> list[int]:
    if not pages:
        raise ValueError("Selecione ao menos uma página.")
    if pages != sorted(pages):
        raise ValueError("As páginas devem estar em ordem crescente.")
    if any(page_number < 1 or page_number > page_count for page_number in pages):
        raise ValueError(f"As páginas devem estar entre 1 e {page_count}.")
    return pages


def _ensure_target_is_not_source(sources: list[Path], target: Path) -> None:
    if any(source.resolve() == target.resolve() for source in sources):
        raise ValueError("O arquivo de saída não pode substituir o original.")


def _write_writer(writer: PdfWriter, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as stream:
        writer.write(stream)
