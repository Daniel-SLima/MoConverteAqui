"""Offline PDF page operations that never alter their source files."""

from pathlib import Path
import shutil
import subprocess
import tempfile

try:
    import fitz
except ModuleNotFoundError:  # pragma: no cover - depends on packaged runtime
    fitz = None
from PIL import Image
from pypdf import PdfReader, PdfWriter

from moorganiza.models import JobOptions, JobResult, QualityProfile


class PasswordProtectedPdfError(ValueError):
    """Raised when an operation receives a PDF that requires a password."""


_PROFILE_DPI = {
    QualityProfile.RECOMMENDED: 150,
    QualityProfile.SMALLER_FILE: 110,
    QualityProfile.BETTER_QUALITY: 220,
}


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


def pdf_to_images(source: Path, target_dir: Path, options: JobOptions) -> list[JobResult]:
    """Render every PDF page to a PNG using the selected offline profile."""
    source = Path(source)
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    dpi = _PROFILE_DPI[options.profile]
    rendered_paths = _render_pdf_pages(source, target_dir / f"{source.stem}_render", dpi)

    results: list[JobResult] = []
    for page_number, rendered_path in enumerate(rendered_paths, start=1):
        target = target_dir / f"{source.stem}_page_{page_number}.png"
        _ensure_target_is_not_source([source], target)
        rendered_path.replace(target)
        results.append(JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size))
    return results


def compress_pdf(source: Path, target: Path, options: JobOptions) -> JobResult:
    """Rebuild a PDF from rendered pages, leaving its source untouched."""
    source = Path(source)
    target = Path(target)
    _ensure_target_is_not_source([source], target)
    dpi = _PROFILE_DPI[options.profile]
    with tempfile.TemporaryDirectory() as temporary_directory:
        rendered_paths = _render_pdf_pages(source, Path(temporary_directory) / "page", dpi)
        images = [Image.open(rendered_path).convert("RGB") for rendered_path in rendered_paths]
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            images[0].save(
                target,
                "PDF",
                save_all=True,
                append_images=images[1:],
                resolution=dpi,
            )
        finally:
            for image in images:
                image.close()

    result = JobResult.success_for(source, target, source.stat().st_size, target.stat().st_size)
    result.warnings.append(
        "A compressão rasteriza cada página como imagem; o texto selecionável pode deixar de estar disponível."
    )
    return result


def _raise_if_password_protected(reader: PdfReader, source: Path) -> None:
    if reader.is_encrypted:
        raise PasswordProtectedPdfError(f"O PDF protegido por senha não pode ser processado: {source.name}")


def _render_pdf_pages(source: Path, prefix: Path, dpi: int) -> list[Path]:
    """Render with PyMuPDF when packaged, otherwise the bundled offline Poppler."""
    if fitz is not None:
        document = fitz.open(source)
        try:
            if document.needs_pass:
                raise PasswordProtectedPdfError(
                    f"O PDF protegido por senha não pode ser processado: {source.name}"
                )
            rendered_paths = []
            for page_number, page in enumerate(document, start=1):
                rendered_path = prefix.with_name(f"{prefix.name}_{page_number}.png")
                page.get_pixmap(dpi=dpi, alpha=False).save(rendered_path)
                rendered_paths.append(rendered_path)
            return rendered_paths
        finally:
            document.close()

    with source.open("rb") as stream:
        _raise_if_password_protected(PdfReader(stream), source)
    renderer = shutil.which("pdftoppm.cmd") or shutil.which("pdftoppm")
    if renderer is None:
        raise RuntimeError("Nenhum renderizador de PDF offline está disponível.")
    renderer_path = Path(renderer)
    bundled_renderer = renderer_path.parents[2] / "native" / "poppler" / "Library" / "bin" / "pdftoppm.exe"
    if bundled_renderer.exists():
        renderer_path = bundled_renderer
    subprocess.run(
        [str(renderer_path), "-png", "-r", str(dpi), str(source), str(prefix)],
        check=True,
        capture_output=True,
        text=True,
    )
    return sorted(prefix.parent.glob(f"{prefix.name}-*.png"), key=_poppler_page_number)


def _poppler_page_number(path: Path) -> int:
    return int(path.stem.rsplit("-", maxsplit=1)[1])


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
